"""Durable SQLAlchemy-backed worker for imports, analyses, scenarios and reports."""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from uuid import NAMESPACE_URL, uuid4, uuid5

from app.db import SessionLocal
from app.models import (
    AnalysisRun,
    Capability,
    Decision,
    Event,
    Job,
    JobStatus,
    Match,
    Report,
    RosterEntry,
    RunStatus,
    Scenario,
    TrackingFrame,
)
from football_core.adapters import iter_skillcorner_tracking
from intelligence.passes import DefenderState, PassCandidate, enumerate_ground_passes
from intelligence.simulation import AgentState, SimulationConfig, simulate_constant_velocity
from reports import EvidenceMoment, render_evidence_csv, render_evidence_html
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session


class JobFailure(RuntimeError):
    def __init__(self, code: str, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.retryable = retryable


def _now() -> datetime:
    return datetime.now(UTC)


def _safe_child(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise JobFailure("unsafe_asset_path", "asset path escaped the configured staging directory") from exc
    return candidate


def _file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clock_ms(value: str) -> int:
    parts = value.split(":")
    if len(parts) == 2:
        hours, minutes, seconds = 0, int(parts[0]), float(parts[1])
    elif len(parts) == 3:
        hours, minutes, seconds = int(parts[0]), int(parts[1]), float(parts[2])
    else:
        raise ValueError(f"invalid event clock {value!r}")
    return round(((hours * 60 + minutes) * 60 + seconds) * 1000)


def _load_bundle(job: Job) -> tuple[Path, dict[str, Any]]:
    staging = Path(os.getenv("OMNIPITCH_UPLOAD_STAGING_DIR", "./data/staging")).resolve()
    asset_key = str(job.request.get("source_asset_key", ""))
    descriptor_path = _safe_child(staging, asset_key)
    if not descriptor_path.is_file():
        raise JobFailure("staged_asset_missing", "the registered bundle descriptor is not present", retryable=True)
    if descriptor_path.stat().st_size > 2_000_000:
        raise JobFailure("descriptor_too_large", "bundle descriptor exceeds 2 MB")
    descriptor = json.loads(descriptor_path.read_text(encoding="utf-8"))
    if descriptor.get("schema") != "skillcorner-open-bundle-v1":
        raise JobFailure("unsupported_bundle_schema", "expected skillcorner-open-bundle-v1")
    file_hashes = descriptor.get("files")
    if not isinstance(file_hashes, dict) or not file_hashes:
        raise JobFailure("invalid_bundle_descriptor", "bundle file hashes are required")
    for relative, expected in file_hashes.items():
        path = _safe_child(descriptor_path.parent, relative)
        if not path.is_file() or _file_hash(path) != expected:
            raise JobFailure("bundle_checksum_mismatch", f"asset checksum failed: {relative}")
    bundle_hash = sha256(json.dumps(file_hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if descriptor.get("bundle_sha256") != bundle_hash or job.request.get("source_hash") != bundle_hash:
        raise JobFailure("bundle_checksum_mismatch", "bundle hash does not match the registered source hash")
    return descriptor_path, descriptor


def _update_progress(db: Session, job: Job, progress: float) -> None:
    job.progress = max(job.progress, min(progress, 0.99))
    job.heartbeat_at = _now()
    db.flush()


def process_import(db: Session, job: Job) -> dict[str, Any]:
    descriptor_path, descriptor = _load_bundle(job)
    source_hash = str(job.request["source_hash"])
    existing = db.scalar(select(Match).where(Match.workspace_id == job.workspace_id, Match.source_hash == source_hash, Match.deleted_at.is_(None)))
    if existing and not job.request.get("create_revision"):
        return {"match_id": existing.id, "revision": existing.revision, "reused": True}
    match_file = _safe_child(descriptor_path.parent, descriptor["match_file"])
    tracking_file = _safe_child(descriptor_path.parent, descriptor["tracking_file"])
    events_file = _safe_child(descriptor_path.parent, descriptor["events_file"]) if descriptor.get("events_file") else None
    metadata = json.loads(match_file.read_text(encoding="utf-8"))
    revision = (
        db.scalar(
            select(func.max(Match.revision)).where(
                Match.workspace_id == job.workspace_id,
                Match.provider == job.request["provider"],
                Match.source_match_id == job.request["source_match_id"],
            )
        )
        or 0
    ) + 1
    match = Match(
        id=str(uuid4()),
        workspace_id=job.workspace_id,
        provider=job.request["provider"],
        source_match_id=job.request["source_match_id"],
        source_hash=source_hash,
        revision=revision,
        competition=job.request.get("competition") or ((metadata.get("competition_edition") or {}).get("name")),
        kickoff_utc=datetime.fromisoformat(str(job.request["kickoff_utc"]).replace("Z", "+00:00")),
        home_team=job.request["home_team"],
        away_team=job.request["away_team"],
        pitch_length_m=float(job.request.get("pitch_length_m", 105)),
        pitch_width_m=float(job.request.get("pitch_width_m", 68)),
        source_metadata={
            "schema_version": job.request["schema_version"],
            "attribution": job.request["attribution"],
            "bundle_schema": descriptor["schema"],
            "clock_convention": "period_relative_ms",
            "coordinate_convention": "center_origin_meters",
            "provider_metadata": {"competition_edition": metadata.get("competition_edition")},
        },
        quality_summary={},
        capabilities=[Capability.TRACKING.value],
        import_status=JobStatus.RUNNING,
    )
    db.add(match)
    db.flush()
    for player in metadata.get("players") or ():
        playing_time = player.get("playing_time") or {}
        db.add(
            RosterEntry(
                match_id=match.id,
                player_id=str(player["id"]),
                provider_player_id=str(player.get("team_player_id") or player["id"]),
                team_id=str(player.get("team_id", "unknown")),
                shirt_no=player.get("number"),
                role=((player.get("player_role") or {}).get("acronym")),
                active_intervals=(playing_time.get("by_period") or []),
            )
        )
    _update_progress(db, job, 0.08)

    batch: list[dict[str, Any]] = []
    total = positioned = observed = interpolated = out_of_bounds = 0
    for sample in iter_skillcorner_tracking(tracking_file, match_id=match.id):
        total += 1
        positioned += int(sample.has_position)
        observed += int(sample.observed and sample.has_position)
        interpolated += int(sample.interpolated and sample.has_position)
        if sample.has_position:
            out_of_bounds += int(abs(sample.x_m or 0) > match.pitch_length_m / 2 + 1 or abs(sample.y_m or 0) > match.pitch_width_m / 2 + 1)
        batch.append(
            {
                "match_id": match.id,
                "period": sample.period,
                "t_ms": sample.t_ms,
                "entity_id": sample.entity_id,
                "entity_type": sample.entity_type.value,
                "x_m": sample.x_m,
                "y_m": sample.y_m,
                "z_m": sample.z_m,
                "observed": sample.observed,
                "interpolated": sample.interpolated,
                "quality": sample.quality,
            }
        )
        if len(batch) >= 10_000:
            db.bulk_insert_mappings(TrackingFrame, batch)
            batch.clear()
            if total % 200_000 < 10_000:
                _update_progress(db, job, min(0.78, 0.08 + total / 2_000_000))
    if batch:
        db.bulk_insert_mappings(TrackingFrame, batch)
    event_count = 0
    if events_file and events_file.is_file():
        with events_file.open("r", encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                if not row.get("event_id") or not row.get("period") or not row.get("time_start"):
                    continue
                provider_event_id = row["event_id"]
                start_ms = _clock_ms(row["time_start"])
                end_ms = _clock_ms(row["time_end"]) if row.get("time_end") else start_ms
                db.add(
                    Event(
                        id=str(uuid5(NAMESPACE_URL, f"skillcorner:{match.source_match_id}:{provider_event_id}")),
                        match_id=match.id,
                        provider_event_id=provider_event_id,
                        period=int(row["period"]),
                        start_ms=start_ms,
                        end_ms=max(start_ms, end_ms),
                        event_type=row.get("event_type") or "provider_event",
                        actor_id=row.get("player_id") or None,
                        receiver_id=row.get("player_targeted_id") or None,
                        outcome=row.get("pass_outcome") or row.get("end_type") or None,
                        source="skillcorner_dynamic_events",
                        confidence=None,
                        eligibility={"provider_event": True, "pose": False},
                    )
                )
                event_count += 1
        # Assign a new list so SQLAlchemy's JSON type always detects the change.
        match.capabilities = [*match.capabilities, Capability.EVENTS.value]
    coverage = positioned / total if total else 0.0
    match.quality_summary = {
        "total_samples": total,
        "position_coverage": coverage,
        "observed_coverage": observed / total if total else 0.0,
        "interpolated_coverage": interpolated / total if total else 0.0,
        "out_of_bounds_count": out_of_bounds,
        "event_count": event_count,
        "pose_coverage": 0.0,
        "warnings": ["Pose-driven orientation must abstain"] + (["Out-of-bounds positions detected"] if out_of_bounds else []),
    }
    match.import_status = JobStatus.SUCCEEDED
    _update_progress(db, job, 0.98)
    return {"match_id": match.id, "revision": match.revision, "tracking_samples": total, "event_count": event_count, "reused": False}


def _analysis_frame(db: Session, match_id: str, period: int, at_ms: int) -> tuple[int, list[TrackingFrame]]:
    t_ms = db.scalar(select(func.max(TrackingFrame.t_ms)).where(TrackingFrame.match_id == match_id, TrackingFrame.period == period, TrackingFrame.t_ms <= at_ms))
    if t_ms is None:
        raise JobFailure("tracking_window_missing", "no causal tracking frame exists for this event")
    return t_ms, list(db.scalars(select(TrackingFrame).where(TrackingFrame.match_id == match_id, TrackingFrame.period == period, TrackingFrame.t_ms == t_ms)).all())


def process_analysis(db: Session, job: Job) -> dict[str, Any]:
    run = db.get(AnalysisRun, job.request.get("analysis_id"))
    if not run or run.workspace_id != job.workspace_id:
        raise JobFailure("analysis_missing", "analysis record was not found")
    match = db.get(Match, run.match_id)
    if not match:
        raise JobFailure("match_missing", "analysis match was not found")
    events = list(db.scalars(select(Event).where(Event.match_id == match.id, Event.event_type.in_(["pass", "player_possession"]), Event.actor_id.is_not(None)).order_by(Event.period, Event.start_ms)).all())
    if not events:
        run.status = RunStatus.FAILED
        run.failure_code = "supported_events_unavailable"
        raise JobFailure("supported_events_unavailable", "no provider pass or player-possession events were available")
    team_by_player = {row.player_id: row.team_id for row in db.scalars(select(RosterEntry).where(RosterEntry.match_id == match.id)).all()}
    produced = 0
    for index, event in enumerate(events):
        if db.scalar(select(Decision.id).where(Decision.run_id == run.id, Decision.event_id == event.id)):
            continue
        try:
            frame_t, rows = _analysis_frame(db, match.id, event.period, event.start_ms)
        except JobFailure:
            continue
        actor = next((row for row in rows if row.entity_id == event.actor_id and row.x_m is not None and row.y_m is not None), None)
        actor_team = team_by_player.get(str(event.actor_id))
        if not actor or not actor_team:
            continue
        teammates = tuple(
            PassCandidate(row.entity_id, row.x_m, row.y_m)
            for row in rows
            if row.entity_type == "player" and row.entity_id != actor.entity_id and team_by_player.get(row.entity_id) == actor_team and row.x_m is not None and row.y_m is not None
        )
        defenders = tuple(
            DefenderState(row.entity_id, row.x_m, row.y_m)
            for row in rows
            if row.entity_type == "player" and team_by_player.get(row.entity_id) not in {None, actor_team} and row.x_m is not None and row.y_m is not None
        )
        options = enumerate_ground_passes(
            passer_xy=(actor.x_m, actor.y_m),
            teammates=teammates,
            defenders=defenders,
            pass_speed_mps=float(run.config.get("pass_speed_mps", 18.0)),
            pitch_length_m=match.pitch_length_m,
            pitch_width_m=match.pitch_width_m,
        )
        metrics = {
            "alternatives": [
                {
                    "action": {"type": "ground_pass", "receiver_id": option.receiver_id},
                    "geometric_feasibility": {
                        "value": option.score,
                        "unit": "relative_score",
                        "estimate_type": "estimated" if option.eligible else "missing",
                        "interval": ([max(0, option.score - 0.1), min(1, option.score + 0.1)] if option.score is not None else None),
                        "model_version": option.model_version,
                        "coverage": match.quality_summary.get("position_coverage"),
                        "eligible": option.eligible,
                        "reason": option.reason,
                    },
                    "distance_m": option.distance_m,
                    "ball_arrival_s": option.ball_arrival_s,
                    "intercept_margin_s": option.minimum_intercept_margin_s,
                }
                for option in options
            ],
            "visibility": {"status": "insufficient_data", "reason": "pose_unavailable"},
            "scan_value": None,
        }
        db.add(
            Decision(
                workspace_id=run.workspace_id,
                run_id=run.id,
                event_id=event.id,
                decision_t_ms=event.start_ms,
                player_id=str(event.actor_id),
                capability=Capability.TRACKING,
                eligibility={"pass_geometry": {"eligible": True}, "pose_visibility": {"eligible": False, "reason": "pose_unavailable"}},
                actual_action={"type": event.event_type, "receiver_id": event.receiver_id, "outcome": event.outcome},
                metrics=metrics,
                uncertainty={"kind": "parameter_sensitivity", "calibrated": False},
                evidence_ids=[f"frames:{event.period}:{frame_t}", f"event:{event.id}"],
                warnings=["Geometric feasibility is not calibrated pass-completion probability", "Pose-driven perception and scan value abstained"],
            )
        )
        produced += 1
        if index % 100 == 0:
            _update_progress(db, job, 0.1 + 0.8 * (index + 1) / len(events))
    run.status = RunStatus.SUCCEEDED
    run.failure_code = None
    return {"analysis_id": run.id, "decision_count": produced, "model_version": run.model_version}


def process_scenario(db: Session, job: Job) -> dict[str, Any]:
    scenario = db.get(Scenario, job.request.get("scenario_id"))
    if not scenario or scenario.workspace_id != job.workspace_id:
        raise JobFailure("scenario_missing", "scenario record was not found")
    decision = db.get(Decision, scenario.decision_id)
    run = db.get(AnalysisRun, decision.run_id) if decision else None
    event = db.get(Event, decision.event_id) if decision else None
    if not decision or not run or not event:
        raise JobFailure("scenario_evidence_missing", "decision evidence was not found")
    frame_t, current = _analysis_frame(db, run.match_id, event.period, decision.decision_t_ms)
    previous_t = db.scalar(select(func.max(TrackingFrame.t_ms)).where(TrackingFrame.match_id == run.match_id, TrackingFrame.period == event.period, TrackingFrame.t_ms < frame_t))
    previous = {row.entity_id: row for row in db.scalars(select(TrackingFrame).where(TrackingFrame.match_id == run.match_id, TrackingFrame.period == event.period, TrackingFrame.t_ms == previous_t)).all()} if previous_t is not None else {}
    dt = (frame_t - previous_t) / 1000 if previous_t is not None and frame_t > previous_t else 0
    agents: list[AgentState] = []
    team_by_player = {row.player_id: row.team_id for row in db.scalars(select(RosterEntry).where(RosterEntry.match_id == run.match_id)).all()}
    for row in current:
        if row.x_m is None or row.y_m is None or row.entity_type != "player":
            continue
        before = previous.get(row.entity_id)
        vx = (row.x_m - before.x_m) / dt if before and before.x_m is not None and dt else 0.0
        vy = (row.y_m - before.y_m) / dt if before and before.y_m is not None and dt else 0.0
        agents.append(AgentState(row.entity_id, team_by_player.get(row.entity_id, "unknown"), row.x_m, row.y_m, vx, vy))
    config = SimulationConfig(
        horizon_s=min(3.0, max(0.5, float(scenario.config.get("scan_duration_s", 0.45)) + 1.5)),
        rollout_count=min(256, int(scenario.config.get("rollout_count", 64))),
        seed=scenario.seed,
    )
    result = simulate_constant_velocity(tuple(agents), config)
    representative_indices = sorted({0, len(result.rollouts) // 2, len(result.rollouts) - 1})
    representatives = []
    for index in representative_indices:
        rollout = result.rollouts[index]
        representatives.append(
            {
                "rollout_index": index,
                "trajectories": {
                    entity_id: [{"t_s": point.t_s, "x_m": point.x_m, "y_m": point.y_m} for point in points]
                    for entity_id, points in rollout.trajectories.items()
                },
            }
        )
    violation_rate = sum(rollout.physical_violation_count for rollout in result.rollouts) / max(1, len(result.rollouts))
    summary = {
        "estimate_type": "simulated",
        "seed": result.seed,
        "rollout_count": len(result.rollouts),
        "horizon_s": result.horizon_s,
        "model_version": result.model_version,
        "mean_constraint_interventions": violation_rate,
        "representative_rollouts": representatives,
        "warnings": ["Conditional short-horizon forecast; not an alternate-history fact", "No scoring probability is produced"],
    }
    scenario.result_summary = summary
    scenario.status = RunStatus.SUCCEEDED
    return {"scenario_id": scenario.id, "status": "succeeded", "rollout_count": len(result.rollouts)}


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        temporary.write(content)
        temporary.flush()
        os.fsync(temporary.fileno())
        temp_path = Path(temporary.name)
    os.replace(temp_path, path)


def process_report(db: Session, job: Job) -> dict[str, Any]:
    report = db.get(Report, job.request.get("report_id"))
    if not report or report.workspace_id != job.workspace_id:
        raise JobFailure("report_missing", "report record was not found")
    decisions = list(db.scalars(select(Decision).where(Decision.workspace_id == report.workspace_id).order_by(Decision.decision_t_ms).limit(500)).all())
    moments = [
        EvidenceMoment(
            moment_id=row.id,
            match_id=(db.get(AnalysisRun, row.run_id).match_id if db.get(AnalysisRun, row.run_id) else "unknown"),
            period=(db.get(Event, row.event_id).period if db.get(Event, row.event_id) else 0),
            start_ms=row.decision_t_ms,
            player_id=row.player_id,
            title=f"Decision by {row.player_id}",
            summary=f"Actual action: {row.actual_action.get('type', 'unknown')}",
            estimate_type="estimated",
            model_version=(db.get(AnalysisRun, row.run_id).model_version if db.get(AnalysisRun, row.run_id) else "unknown"),
            evidence_ids=tuple(row.evidence_ids),
            warnings=tuple(row.warnings),
        )
        for row in decisions
    ]
    artifact_root = Path(os.getenv("OMNIPITCH_ARTIFACT_DIR", "./data/artifacts")).resolve()
    suffix = "csv" if report.report_type == "evidence_csv" else "html"
    artifact = _safe_child(artifact_root, f"reports/{report.id}.{suffix}")
    if suffix == "csv":
        content = render_evidence_csv(moments)
    else:
        content = render_evidence_html(moments, title="OmniPitch evidence report", provenance="workspace-authorized match data", report_version=report.version)
    _atomic_write(artifact, content)
    report.artifact_uri = f"artifact://reports/{artifact.name}"
    report.status = JobStatus.SUCCEEDED
    return {"report_id": report.id, "artifact_uri": report.artifact_uri, "moment_count": len(moments)}


def process_delete(db: Session, job: Job) -> dict[str, Any]:
    match_id = job.request.get("match_id")
    match = db.get(Match, match_id)
    if not match or match.workspace_id != job.workspace_id:
        return {"match_id": match_id, "already_deleted": True}
    # The public record is already hidden by deleted_at.  Purge large sample
    # rows now; metadata remains as an auditable tombstone until retention expiry.
    db.execute(delete(TrackingFrame).where(TrackingFrame.match_id == match.id))
    match.source_metadata = {**match.source_metadata, "purged_at": _now().isoformat()}
    match.quality_summary = {"purged": True}
    match.capabilities = []
    return {"match_id": match.id, "tracking_purged": True, "metadata_tombstone_retained": True}


Handler = Callable[[Session, Job], dict[str, Any]]
HANDLERS: dict[str, Handler] = {
    "import_match": process_import,
    "run_analysis": process_analysis,
    "run_scenario": process_scenario,
    "generate_report": process_report,
    "delete_match": process_delete,
}


class DatabaseWorker:
    def __init__(self, worker_id: str | None = None) -> None:
        self.worker_id = worker_id or f"worker-{uuid4()}"

    def run_once(self, preferred_job_id: str | None = None) -> bool:
        with SessionLocal() as db:
            query = select(Job).where(Job.status == JobStatus.QUEUED)
            query = query.where(Job.id == preferred_job_id) if preferred_job_id else query.order_by(Job.created_at)
            job = db.scalar(query.limit(1).with_for_update(skip_locked=True))
            if not job:
                return False
            if job.attempt >= job.max_attempts:
                job.status = JobStatus.FAILED
                job.error_code = "attempt_limit_exhausted"
                job.error_message = "The job exhausted its configured attempts."
                job.retryable = False
                db.commit()
                return True
            job.status = JobStatus.RUNNING
            job.attempt += 1
            job.heartbeat_at = _now()
            job.progress = max(0.01, job.progress)
            db.commit()
            job_id = job.id
        try:
            with SessionLocal() as db:
                job = db.get(Job, job_id)
                if not job:
                    return True
                handler = HANDLERS.get(job.kind)
                if not handler:
                    raise JobFailure("handler_unavailable", f"no handler is registered for {job.kind}")
                result = handler(db, job)
                job.result = result
                job.progress = 1.0
                job.status = JobStatus.SUCCEEDED
                job.error_code = None
                job.error_message = None
                job.retryable = False
                job.heartbeat_at = _now()
                db.commit()
        except JobFailure as exc:
            with SessionLocal() as db:
                job = db.get(Job, job_id)
                if job:
                    job.error_code = exc.code
                    job.error_message = str(exc)
                    job.retryable = exc.retryable
                    job.status = JobStatus.QUEUED if exc.retryable and job.attempt < job.max_attempts else JobStatus.FAILED
                    job.heartbeat_at = _now()
                    db.commit()
        except Exception as exc:  # defensive job boundary; details stay in service logs
            with SessionLocal() as db:
                job = db.get(Job, job_id)
                if job:
                    job.error_code = "unexpected_worker_error"
                    job.error_message = str(exc)[:2000]
                    job.retryable = False
                    job.status = JobStatus.FAILED
                    job.heartbeat_at = _now()
                    db.commit()
        return True
