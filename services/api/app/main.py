from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from hashlib import sha256
from math import ceil
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from .auth import (
    ADMIN_ROLES,
    ANALYZE_ROLES,
    COACH_ROLES,
    READ_ROLES,
    Principal,
    Role,
    authorize_workspace,
    current_principal,
)
from .db import Base, SessionLocal, engine, get_db
from .errors import ApiError, api_error_handler, error_payload, validation_error_handler
from .models import (
    AnalysisRun,
    Assignment,
    AssignmentAttempt,
    AuditEvent,
    Bookmark,
    Decision,
    Event,
    Job,
    JobStatus,
    Match,
    Membership,
    Report,
    RosterEntry,
    RunStatus,
    Scenario,
    TrackingFrame,
    User,
    Workspace,
)
from .schemas import (
    AnalysisCreate,
    AssignmentCreate,
    AttemptCreate,
    BookmarkCreate,
    ImportManifest,
    ReportCreate,
    ScenarioCreate,
)
from .seed import seed_synthetic_fixture
from .settings import get_settings

settings = get_settings()
Db = Annotated[Session, Depends(get_db)]
CurrentPrincipal = Annotated[Principal, Depends(current_principal)]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_create_schema:
        Base.metadata.create_all(bind=engine)
    if settings.seed_synthetic_fixture and settings.environment in {"development", "test"}:
        with SessionLocal() as db:
            seed_synthetic_fixture(db)
    yield


app = FastAPI(
    title="OmniPitch API",
    version="0.4.0",
    summary="Evidence-first football decision intelligence",
    description=(
        "Versioned, tenant-isolated APIs for authorized match data, causal analyses, "
        "coaching workflows and explicitly gated experimental intelligence."
    ),
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    if len(request_id) > 80 or any(ord(char) < 32 for char in request_id):
        request_id = str(uuid4())
    request.state.request_id = request_id
    try:
        response = await call_next(request)
    except ApiError:
        raise
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.exception_handler(Exception)
async def unexpected_error(request: Request, _exc: Exception):
    # Details are logged by the server and never reflected to the client.
    return JSONResponse(
        status_code=500,
        content=error_payload(request, "internal_error", "The request could not be completed."),
    )


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _enum(value: Any) -> Any:
    return getattr(value, "value", value)


def _match_dict(match: Match) -> dict[str, Any]:
    return {
        "id": match.id,
        "workspace_id": match.workspace_id,
        "provider": match.provider,
        "source_match_id": match.source_match_id,
        "revision": match.revision,
        "competition": match.competition,
        "kickoff_utc": _iso(match.kickoff_utc),
        "home_team": match.home_team,
        "away_team": match.away_team,
        "pitch_length_m": match.pitch_length_m,
        "pitch_width_m": match.pitch_width_m,
        "source_metadata": match.source_metadata,
        "quality_summary": match.quality_summary,
        "capabilities": match.capabilities,
        "import_status": _enum(match.import_status),
        "created_at": _iso(match.created_at),
        "updated_at": _iso(match.updated_at),
    }


def _job_dict(job: Job) -> dict[str, Any]:
    return {
        "id": job.id,
        "workspace_id": job.workspace_id,
        "kind": job.kind,
        "status": _enum(job.status),
        "progress": job.progress,
        "result": job.result,
        "error": (
            {
                "code": job.error_code,
                "message": job.error_message,
                "retryable": job.retryable,
            }
            if job.error_code
            else None
        ),
        "heartbeat_at": _iso(job.heartbeat_at),
        "created_at": _iso(job.created_at),
        "updated_at": _iso(job.updated_at),
    }


def _audit(
    db: Session,
    *,
    context: Any,
    action: str,
    resource_type: str,
    resource_id: str,
    request_id: str | None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            workspace_id=context.workspace_id,
            actor_id=context.user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            request_id=request_id,
        )
    )


def _safe_enqueue(job_id: str) -> bool:
    """Publish a job reference if Redis is available; DB state remains authoritative."""

    try:
        import redis

        client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.15, socket_timeout=0.15)
        client.rpush("omnipitch:jobs", job_id)
        client.close()
        return True
    except Exception:  # local API may run without Redis; a worker can also poll the DB
        return False


def _resource_match(db: Session, match_id: str) -> Match:
    match = db.scalar(select(Match).where(Match.id == match_id, Match.deleted_at.is_(None)))
    if not match:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    return match


def _paginate(total: int, page: int, page_size: int, items: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0,
    }


@app.get(f"{settings.api_prefix}/health", tags=["operations"])
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "omnipitch-api", "version": app.version}


@app.get(f"{settings.api_prefix}/ready", tags=["operations"])
def ready(db: Db) -> dict[str, Any]:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "reachable"}


@app.get(f"{settings.api_prefix}/workspaces", tags=["workspaces"])
def list_workspaces(db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .join(User, User.id == Membership.user_id)
        .where(User.subject == principal.subject, User.disabled.is_(False))
        .order_by(Workspace.name)
    ).all()
    return {
        "items": [
            {"id": workspace.id, "name": workspace.name, "role": _enum(role), "retention_policy": workspace.retention_policy}
            for workspace, role in rows
        ]
    }


@app.post(f"{settings.api_prefix}/workspaces/{{workspace_id}}/imports", status_code=status.HTTP_202_ACCEPTED, tags=["imports"])
def create_import(
    workspace_id: str,
    payload: ImportManifest,
    request: Request,
    db: Db,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    context = authorize_workspace(db, principal, workspace_id, ANALYZE_ROLES)
    key = (idempotency_key or f"import:{payload.source_hash}:{int(payload.create_revision)}")[:160]
    existing = db.scalar(select(Job).where(Job.workspace_id == workspace_id, Job.idempotency_key == key))
    if existing:
        return {"job_id": existing.id, "status": _enum(existing.status), "reused": True, "queue_published": False}
    previous = db.scalar(
        select(Match)
        .where(Match.workspace_id == workspace_id, Match.source_hash == payload.source_hash, Match.deleted_at.is_(None))
        .order_by(Match.revision.desc())
    )
    if previous and not payload.create_revision:
        return {
            "job_id": None,
            "match_id": previous.id,
            "status": "succeeded",
            "reused": True,
            "message": "The identical source is already registered.",
        }
    job = Job(
        workspace_id=workspace_id,
        kind="import_match",
        idempotency_key=key,
        request=payload.model_dump(mode="json"),
        status=JobStatus.QUEUED,
    )
    db.add(job)
    db.flush()
    _audit(
        db,
        context=context,
        action="import.queued",
        resource_type="job",
        resource_id=job.id,
        request_id=request.state.request_id,
        details={"provider": payload.provider, "source_hash_prefix": payload.source_hash[:12]},
    )
    db.commit()
    return {"job_id": job.id, "status": "queued", "reused": False, "queue_published": _safe_enqueue(job.id)}


@app.get(f"{settings.api_prefix}/jobs/{{job_id}}", tags=["jobs"])
def get_job(job_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    job = db.get(Job, job_id)
    if not job:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, job.workspace_id, READ_ROLES)
    return _job_dict(job)


@app.post(f"{settings.api_prefix}/jobs/{{job_id}}/cancel", tags=["jobs"])
def cancel_job(job_id: str, request: Request, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    job = db.get(Job, job_id)
    if not job:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    context = authorize_workspace(db, principal, job.workspace_id, ANALYZE_ROLES)
    if job.status in {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED}:
        return _job_dict(job)
    job.status = JobStatus.CANCELLED
    _audit(db, context=context, action="job.cancelled", resource_type="job", resource_id=job.id, request_id=request.state.request_id)
    db.commit()
    return _job_dict(job)


@app.get(f"{settings.api_prefix}/matches", tags=["matches"])
def list_matches(
    db: Db,
    principal: CurrentPrincipal,
    workspace_id: Annotated[str, Query(min_length=1, max_length=36)],
    team: Annotated[str | None, Query(max_length=160)] = None,
    provider: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    authorize_workspace(db, principal, workspace_id, READ_ROLES)
    page_size = min(page_size, settings.max_page_size)
    predicates = [Match.workspace_id == workspace_id, Match.deleted_at.is_(None)]
    if team:
        predicates.append(or_(Match.home_team.ilike(f"%{team}%"), Match.away_team.ilike(f"%{team}%")))
    if provider:
        predicates.append(Match.provider == provider)
    total = db.scalar(select(func.count()).select_from(Match).where(*predicates)) or 0
    rows = db.scalars(
        select(Match)
        .where(*predicates)
        .order_by(Match.kickoff_utc.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return _paginate(total, page, page_size, [_match_dict(row) for row in rows])


@app.get(f"{settings.api_prefix}/matches/{{match_id}}", tags=["matches"])
def get_match(match_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    match = _resource_match(db, match_id)
    authorize_workspace(db, principal, match.workspace_id, READ_ROLES)
    roster = db.scalars(select(RosterEntry).where(RosterEntry.match_id == match.id).order_by(RosterEntry.team_id, RosterEntry.shirt_no)).all()
    result = _match_dict(match)
    result["roster"] = [
        {
            "player_id": row.player_id,
            "provider_player_id": row.provider_player_id,
            "team_id": row.team_id,
            "shirt_no": row.shirt_no,
            "role": row.role,
            "active_intervals": row.active_intervals,
        }
        for row in roster
    ]
    return result


@app.get(f"{settings.api_prefix}/matches/{{match_id}}/frames", tags=["matches"])
def get_frames(
    match_id: str,
    db: Db,
    principal: CurrentPrincipal,
    period: Annotated[int, Query(ge=1, le=9)],
    start_ms: Annotated[int, Query(ge=0)],
    end_ms: Annotated[int, Query(ge=0)],
) -> dict[str, Any]:
    match = _resource_match(db, match_id)
    authorize_workspace(db, principal, match.workspace_id, READ_ROLES)
    if end_ms <= start_ms:
        raise ApiError(422, "invalid_frame_window", "end_ms must be greater than start_ms.")
    if end_ms - start_ms > settings.max_frame_window_ms:
        raise ApiError(
            422,
            "frame_window_too_large",
            f"Frame requests are limited to {settings.max_frame_window_ms} ms.",
            {"max_window_ms": settings.max_frame_window_ms},
        )
    rows = db.scalars(
        select(TrackingFrame)
        .where(
            TrackingFrame.match_id == match.id,
            TrackingFrame.period == period,
            TrackingFrame.t_ms.between(start_ms, end_ms),
        )
        .order_by(TrackingFrame.t_ms, TrackingFrame.entity_id)
        .limit(100_000)
    ).all()
    frames: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        frames.setdefault(row.t_ms, []).append(
            {
                "entity_id": row.entity_id,
                "entity_type": row.entity_type,
                "x_m": row.x_m,
                "y_m": row.y_m,
                "z_m": row.z_m,
                "observed": row.observed,
                "interpolated": row.interpolated,
                "quality": row.quality,
            }
        )
    return {
        "match_id": match.id,
        "period": period,
        "clock_convention": match.source_metadata.get("clock_convention", "period_relative_ms"),
        "coordinate_convention": "center_origin_meters",
        "frames": [{"t_ms": clock, "entities": entities} for clock, entities in frames.items()],
        "count": len(frames),
    }


@app.get(f"{settings.api_prefix}/matches/{{match_id}}/events", tags=["matches"])
def get_events(
    match_id: str,
    db: Db,
    principal: CurrentPrincipal,
    event_type: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 100,
) -> dict[str, Any]:
    match = _resource_match(db, match_id)
    authorize_workspace(db, principal, match.workspace_id, READ_ROLES)
    page_size = min(page_size, settings.max_page_size)
    predicates: list[Any] = [Event.match_id == match.id]
    if event_type:
        predicates.append(Event.event_type == event_type)
    total = db.scalar(select(func.count()).select_from(Event).where(*predicates)) or 0
    rows = db.scalars(select(Event).where(*predicates).order_by(Event.period, Event.start_ms).offset((page - 1) * page_size).limit(page_size)).all()
    return _paginate(
        total,
        page,
        page_size,
        [
            {
                "id": row.id,
                "period": row.period,
                "start_ms": row.start_ms,
                "end_ms": row.end_ms,
                "event_type": row.event_type,
                "actor_id": row.actor_id,
                "receiver_id": row.receiver_id,
                "outcome": row.outcome,
                "source": row.source,
                "confidence": row.confidence,
                "eligibility": row.eligibility,
            }
            for row in rows
        ],
    )


@app.post(f"{settings.api_prefix}/matches/{{match_id}}/analyses", status_code=202, tags=["analysis"])
def create_analysis(
    match_id: str,
    payload: AnalysisCreate,
    request: Request,
    db: Db,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    match = _resource_match(db, match_id)
    context = authorize_workspace(db, principal, match.workspace_id, ANALYZE_ROLES)
    config = payload.model_dump(mode="json")
    if payload.orientation_source == "pose" and "tracking_pose" not in match.capabilities:
        raise ApiError(422, "capability_unavailable", "Pose orientation is not eligible for this match.", {"available": match.capabilities})
    config_hash = sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    existing = db.scalar(
        select(AnalysisRun).where(
            AnalysisRun.match_id == match.id,
            AnalysisRun.input_hash == match.source_hash,
            AnalysisRun.config_hash == config_hash,
            AnalysisRun.model_version == payload.model_version,
        )
    )
    if existing:
        return {"analysis_id": existing.id, "status": _enum(existing.status), "reused": True}
    run = AnalysisRun(
        workspace_id=match.workspace_id,
        match_id=match.id,
        model_version=payload.model_version,
        feature_version=payload.feature_version,
        config_hash=config_hash,
        input_hash=match.source_hash,
        config=config,
        status=RunStatus.QUEUED,
    )
    db.add(run)
    db.flush()
    key = (idempotency_key or f"analysis:{run.id}")[:160]
    job = Job(
        workspace_id=match.workspace_id,
        kind="run_analysis",
        idempotency_key=key,
        request={"analysis_id": run.id, "match_id": match.id},
        status=JobStatus.QUEUED,
    )
    db.add(job)
    _audit(db, context=context, action="analysis.queued", resource_type="analysis", resource_id=run.id, request_id=request.state.request_id, details={"job_id": job.id})
    db.commit()
    return {"analysis_id": run.id, "job_id": job.id, "status": "queued", "reused": False, "queue_published": _safe_enqueue(job.id)}


@app.get(f"{settings.api_prefix}/analyses/{{analysis_id}}/decisions", tags=["analysis"])
def list_decisions(
    analysis_id: str,
    db: Db,
    principal: CurrentPrincipal,
    player_id: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 100,
) -> dict[str, Any]:
    run = db.get(AnalysisRun, analysis_id)
    if not run:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, run.workspace_id, READ_ROLES)
    predicates: list[Any] = [Decision.run_id == run.id]
    if player_id:
        predicates.append(Decision.player_id == player_id)
    total = db.scalar(select(func.count()).select_from(Decision).where(*predicates)) or 0
    rows = db.scalars(select(Decision).where(*predicates).order_by(Decision.decision_t_ms).offset((page - 1) * page_size).limit(page_size)).all()
    return _paginate(
        total,
        page,
        page_size,
        [
            {
                "id": row.id,
                "event_id": row.event_id,
                "decision_t_ms": row.decision_t_ms,
                "player_id": row.player_id,
                "capability": _enum(row.capability),
                "eligibility": row.eligibility,
                "actual_action": row.actual_action,
                "warnings": row.warnings,
            }
            for row in rows
        ],
    )


@app.get(f"{settings.api_prefix}/analyses/{{analysis_id}}", tags=["analysis"])
def get_analysis(analysis_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    run = db.get(AnalysisRun, analysis_id)
    if not run:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, run.workspace_id, READ_ROLES)
    return {
        "id": run.id,
        "match_id": run.match_id,
        "model_version": run.model_version,
        "feature_version": run.feature_version,
        "config_hash": run.config_hash,
        "input_hash": run.input_hash,
        "config": run.config,
        "status": _enum(run.status),
        "failure_code": run.failure_code,
        "created_at": _iso(run.created_at),
        "updated_at": _iso(run.updated_at),
    }


@app.get(f"{settings.api_prefix}/decisions/{{decision_id}}", tags=["analysis"])
def get_decision(decision_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    decision = db.get(Decision, decision_id)
    if not decision:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, decision.workspace_id, READ_ROLES)
    run = db.get(AnalysisRun, decision.run_id)
    event = db.get(Event, decision.event_id)
    match = db.get(Match, run.match_id) if run else None
    return {
        "decision_id": decision.id,
        "match_revision": f"{match.id}:r{match.revision}" if match else None,
        "period": event.period if event else None,
        "decision_t_ms": decision.decision_t_ms,
        "player_id": decision.player_id,
        "capability": _enum(decision.capability),
        "analysis_version": run.model_version if run else None,
        "feature_version": run.feature_version if run else None,
        "eligibility": decision.eligibility,
        "actual_action": decision.actual_action,
        "metrics": decision.metrics,
        "uncertainty": decision.uncertainty,
        "evidence_refs": decision.evidence_ids,
        "warnings": decision.warnings,
    }


@app.post(f"{settings.api_prefix}/decisions/{{decision_id}}/scenarios", status_code=202, tags=["scenarios"])
def create_scenario(
    decision_id: str,
    payload: ScenarioCreate,
    request: Request,
    db: Db,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    decision = db.get(Decision, decision_id)
    if not decision:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    context = authorize_workspace(db, principal, decision.workspace_id, ANALYZE_ROLES)
    if payload.changed_observation and _enum(decision.capability) != "tracking_pose":
        raise ApiError(
            422,
            "capability_unavailable",
            "Changed-observation scenarios require eligible pose data; this decision can run action-only geometry.",
        )
    body = payload.model_dump(mode="json")
    key = (idempotency_key or f"scenario:{decision.id}:{sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}")[:160]
    existing_job = db.scalar(select(Job).where(Job.workspace_id == decision.workspace_id, Job.idempotency_key == key))
    if existing_job:
        return {"job_id": existing_job.id, "status": _enum(existing_job.status), "reused": True, "scenario_id": (existing_job.request or {}).get("scenario_id")}
    scenario = Scenario(
        workspace_id=decision.workspace_id,
        decision_id=decision.id,
        changed_action=payload.changed_action,
        changed_observation=payload.changed_observation,
        seed=payload.seed,
        simulator_version="constant-velocity-0.2",
        config={key: value for key, value in body.items() if key not in {"changed_action", "changed_observation", "seed"}},
        status=RunStatus.QUEUED,
    )
    db.add(scenario)
    db.flush()
    job = Job(
        workspace_id=decision.workspace_id,
        kind="run_scenario",
        idempotency_key=key,
        request={"scenario_id": scenario.id},
        status=JobStatus.QUEUED,
    )
    db.add(job)
    _audit(db, context=context, action="scenario.queued", resource_type="scenario", resource_id=scenario.id, request_id=request.state.request_id, details={"job_id": job.id, "seed": payload.seed})
    db.commit()
    return {"scenario_id": scenario.id, "job_id": job.id, "status": "queued", "reused": False, "queue_published": _safe_enqueue(job.id)}


@app.get(f"{settings.api_prefix}/scenarios/{{scenario_id}}", tags=["scenarios"])
def get_scenario(scenario_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    scenario = db.get(Scenario, scenario_id)
    if not scenario:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, scenario.workspace_id, READ_ROLES)
    return {
        "id": scenario.id,
        "decision_id": scenario.decision_id,
        "changed_action": scenario.changed_action,
        "changed_observation": scenario.changed_observation,
        "seed": scenario.seed,
        "simulator_version": scenario.simulator_version,
        "config": scenario.config,
        "status": _enum(scenario.status),
        "result_summary": scenario.result_summary,
        "result_uri": scenario.result_uri,
        "created_at": _iso(scenario.created_at),
        "updated_at": _iso(scenario.updated_at),
    }


@app.get(f"{settings.api_prefix}/players/{{player_id}}/trends", tags=["profiles"])
def player_trends(
    player_id: str,
    db: Db,
    principal: CurrentPrincipal,
    workspace_id: Annotated[str, Query(min_length=1, max_length=36)],
    minimum_sample: Annotated[int, Query(ge=1, le=500)] = 20,
) -> dict[str, Any]:
    authorize_workspace(db, principal, workspace_id, READ_ROLES)
    rows = db.scalars(select(Decision).where(Decision.workspace_id == workspace_id, Decision.player_id == player_id).order_by(Decision.decision_t_ms)).all()
    pose_eligible = sum(bool((row.eligibility.get("pose_visibility") or {}).get("eligible")) for row in rows)
    return {
        "player_id": player_id,
        "sample_count": len(rows),
        "minimum_sample": minimum_sample,
        "comparison_eligible": len(rows) >= minimum_sample,
        "comparison_reason": None if len(rows) >= minimum_sample else "minimum_eligible_sample_not_met",
        "coverage": {"pose_eligible_count": pose_eligible, "pose_coverage": pose_eligible / len(rows) if rows else 0.0},
        "trends": [],
        "underlying_decision_ids": [row.id for row in rows],
        "warnings": ["No cross-player ranking is produced without comparable roles, sources and sample sizes"],
    }


@app.post(f"{settings.api_prefix}/bookmarks", status_code=201, tags=["coaching"])
def create_bookmark(payload: BookmarkCreate, request: Request, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    context = authorize_workspace(db, principal, payload.workspace_id, COACH_ROLES)
    match = _resource_match(db, payload.match_id)
    if match.workspace_id != payload.workspace_id:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    if payload.decision_id:
        decision = db.get(Decision, payload.decision_id)
        if not decision or decision.workspace_id != payload.workspace_id:
            raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    bookmark = Bookmark(
        workspace_id=payload.workspace_id,
        creator_id=context.user_id,
        match_id=payload.match_id,
        decision_id=payload.decision_id,
        sequence_start_ms=payload.sequence_start_ms,
        sequence_end_ms=payload.sequence_end_ms,
        tags=payload.tags,
        comment=payload.comment,
        evidence_state=payload.evidence_state,
    )
    db.add(bookmark)
    db.flush()
    _audit(db, context=context, action="bookmark.created", resource_type="bookmark", resource_id=bookmark.id, request_id=request.state.request_id)
    db.commit()
    return {"id": bookmark.id, "created_at": _iso(bookmark.created_at)}


@app.get(f"{settings.api_prefix}/bookmarks", tags=["coaching"])
def list_bookmarks(db: Db, principal: CurrentPrincipal, workspace_id: Annotated[str, Query(min_length=1, max_length=36)]) -> dict[str, Any]:
    authorize_workspace(db, principal, workspace_id, READ_ROLES)
    rows = db.scalars(select(Bookmark).where(Bookmark.workspace_id == workspace_id).order_by(Bookmark.created_at.desc()).limit(200)).all()
    return {"items": [{"id": row.id, "match_id": row.match_id, "decision_id": row.decision_id, "sequence_start_ms": row.sequence_start_ms, "sequence_end_ms": row.sequence_end_ms, "tags": row.tags, "comment": row.comment, "evidence_state": row.evidence_state, "created_at": _iso(row.created_at)} for row in rows]}


@app.post(f"{settings.api_prefix}/assignments", status_code=201, tags=["coaching"])
def create_assignment(payload: AssignmentCreate, request: Request, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    context = authorize_workspace(db, principal, payload.workspace_id, COACH_ROLES)
    bookmark = db.get(Bookmark, payload.bookmark_id)
    assignee_membership = db.scalar(select(Membership).where(Membership.workspace_id == payload.workspace_id, Membership.user_id == payload.assignee_id))
    if not bookmark or bookmark.workspace_id != payload.workspace_id or not assignee_membership:
        raise ApiError(404, "resource_not_found", "The bookmark or assignee was not found in this workspace.")
    assignment = Assignment(
        workspace_id=payload.workspace_id,
        creator_id=context.user_id,
        assignee_id=payload.assignee_id,
        bookmark_id=payload.bookmark_id,
        prompt=payload.prompt,
        due_at=payload.due_at,
    )
    db.add(assignment)
    db.flush()
    _audit(db, context=context, action="assignment.created", resource_type="assignment", resource_id=assignment.id, request_id=request.state.request_id, details={"assignee_id": payload.assignee_id})
    db.commit()
    return {"id": assignment.id, "status": assignment.status, "created_at": _iso(assignment.created_at)}


@app.get(f"{settings.api_prefix}/assignments", tags=["coaching"])
def list_assignments(db: Db, principal: CurrentPrincipal, workspace_id: Annotated[str, Query(min_length=1, max_length=36)]) -> dict[str, Any]:
    context = authorize_workspace(db, principal, workspace_id, READ_ROLES)
    query = select(Assignment).where(Assignment.workspace_id == workspace_id)
    if context.role is Role.PLAYER:
        query = query.where(Assignment.assignee_id == context.user_id)
    rows = db.scalars(query.order_by(Assignment.created_at.desc()).limit(200)).all()
    return {"items": [{"id": row.id, "assignee_id": row.assignee_id, "bookmark_id": row.bookmark_id, "prompt": row.prompt, "status": row.status, "due_at": _iso(row.due_at), "coach_feedback": row.coach_feedback, "created_at": _iso(row.created_at)} for row in rows]}


@app.post(f"{settings.api_prefix}/assignments/{{assignment_id}}/attempts", status_code=201, tags=["coaching"])
def create_attempt(assignment_id: str, payload: AttemptCreate, request: Request, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    context = authorize_workspace(db, principal, assignment.workspace_id, READ_ROLES)
    if context.role is Role.PLAYER and assignment.assignee_id != context.user_id:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    attempt = AssignmentAttempt(
        workspace_id=assignment.workspace_id,
        assignment_id=assignment.id,
        user_id=context.user_id,
        selected_action=payload.selected_action,
        response_time_ms=payload.response_time_ms,
        self_reflection=payload.self_reflection,
        revealed_at=datetime.now(UTC),
    )
    assignment.status = "completed"
    db.add(attempt)
    db.flush()
    _audit(db, context=context, action="assignment.attempted", resource_type="assignment_attempt", resource_id=attempt.id, request_id=request.state.request_id, details={"assignment_id": assignment.id})
    db.commit()
    return {"id": attempt.id, "assignment_id": assignment.id, "revealed_at": _iso(attempt.revealed_at)}


@app.post(f"{settings.api_prefix}/reports", status_code=202, tags=["reports"])
def create_report(
    payload: ReportCreate,
    request: Request,
    db: Db,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    context = authorize_workspace(db, principal, payload.workspace_id, COACH_ROLES)
    body = payload.model_dump(mode="json")
    key = (idempotency_key or f"report:{sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}")[:160]
    existing = db.scalar(select(Job).where(Job.workspace_id == payload.workspace_id, Job.idempotency_key == key))
    if existing:
        return {"job_id": existing.id, "status": _enum(existing.status), "reused": True, "report_id": (existing.request or {}).get("report_id")}
    report = Report(
        workspace_id=payload.workspace_id,
        creator_id=context.user_id,
        report_type=payload.report_type,
        filters=payload.filters,
        version=payload.version,
        status=JobStatus.QUEUED,
    )
    db.add(report)
    db.flush()
    job = Job(
        workspace_id=payload.workspace_id,
        kind="generate_report",
        idempotency_key=key,
        request={"report_id": report.id},
        status=JobStatus.QUEUED,
    )
    db.add(job)
    _audit(db, context=context, action="report.queued", resource_type="report", resource_id=report.id, request_id=request.state.request_id, details={"job_id": job.id})
    db.commit()
    return {"report_id": report.id, "job_id": job.id, "status": "queued", "reused": False, "queue_published": _safe_enqueue(job.id)}


@app.get(f"{settings.api_prefix}/reports/{{report_id}}", tags=["reports"])
def get_report(report_id: str, db: Db, principal: CurrentPrincipal) -> dict[str, Any]:
    report = db.get(Report, report_id)
    if not report:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, report.workspace_id, READ_ROLES)
    return {
        "id": report.id,
        "report_type": report.report_type,
        "filters": report.filters,
        "version": report.version,
        "status": _enum(report.status),
        "artifact_available": bool(report.artifact_uri),
        "warnings": report.warnings,
        "created_at": _iso(report.created_at),
        "updated_at": _iso(report.updated_at),
    }


@app.get(f"{settings.api_prefix}/reports/{{report_id}}/artifact", tags=["reports"])
def download_report(report_id: str, db: Db, principal: CurrentPrincipal):
    report = db.get(Report, report_id)
    if not report:
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    authorize_workspace(db, principal, report.workspace_id, READ_ROLES)
    if not report.artifact_uri or not report.artifact_uri.startswith("artifact://reports/"):
        raise ApiError(409, "artifact_not_ready", "The report artifact is not available.")
    filename = report.artifact_uri.removeprefix("artifact://reports/")
    if Path(filename).name != filename:
        raise ApiError(500, "invalid_artifact_reference", "The stored artifact reference is invalid.")
    path = (Path(os.getenv("OMNIPITCH_ARTIFACT_DIR", "./data/artifacts")) / "reports" / filename).resolve()
    if not path.is_file():
        raise ApiError(410, "artifact_expired", "The report artifact is no longer retained.")
    media_type = "text/csv" if path.suffix == ".csv" else "text/html"
    return FileResponse(path, media_type=media_type, filename=f"omnipitch-{report.id}{path.suffix}")


@app.delete(f"{settings.api_prefix}/matches/{{match_id}}", status_code=202, tags=["matches"])
def delete_match(
    match_id: str,
    request: Request,
    db: Db,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    match = _resource_match(db, match_id)
    context = authorize_workspace(db, principal, match.workspace_id, ADMIN_ROLES)
    match.deleted_at = datetime.now(UTC)
    key = (idempotency_key or f"delete:{match.id}:r{match.revision}")[:160]
    job = db.scalar(select(Job).where(Job.workspace_id == match.workspace_id, Job.idempotency_key == key))
    if not job:
        job = Job(
            workspace_id=match.workspace_id,
            kind="delete_match",
            idempotency_key=key,
            request={"match_id": match.id, "backup_expiry_policy": match.source_metadata.get("backup_expiry_policy")},
            status=JobStatus.QUEUED,
        )
        db.add(job)
    _audit(db, context=context, action="match.deletion_queued", resource_type="match", resource_id=match.id, request_id=request.state.request_id, details={"job_id": job.id})
    db.commit()
    return {"match_id": match.id, "job_id": job.id, "status": "queued", "recoverable_until": None, "queue_published": _safe_enqueue(job.id)}
