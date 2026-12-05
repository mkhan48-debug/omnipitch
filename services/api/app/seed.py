"""Deterministic, clearly labeled fixture for local development and CI only."""

from __future__ import annotations

from datetime import UTC, datetime
from math import cos, sin

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import (
    AnalysisRun,
    Capability,
    Decision,
    Event,
    JobStatus,
    Match,
    Membership,
    Role,
    RosterEntry,
    RunStatus,
    TrackingFrame,
    User,
    Workspace,
)

WORKSPACE_ID = "sample-workspace"
USER_ID = "sample-owner"
MATCH_ID = "synthetic-rivermouth-northstar"
RUN_ID = "synthetic-baseline-run"
DECISION_ID = "synthetic-decision-3104000"


HOME = (
    ("home-1", 1, "A. Reed", "GK", 8.0, 34.0),
    ("home-2", 2, "T. Hale", "RB", 27.0, 57.0),
    ("home-4", 4, "S. Novak", "CB", 25.0, 40.0),
    ("home-5", 5, "D. Mensah", "CB", 25.0, 24.0),
    ("home-3", 3, "E. Vidal", "LB", 31.0, 9.0),
    ("home-6", 6, "L. Chen", "DM", 42.0, 39.0),
    ("home-8", 8, "M. Costa", "CM", 52.0, 25.0),
    ("home-10", 10, "K. Diallo", "AM", 64.0, 36.0),
    ("home-7", 7, "R. Park", "RW", 70.0, 57.0),
    ("home-11", 11, "J. Okafor", "LW", 71.0, 12.0),
    ("home-9", 9, "N. Silva", "ST", 78.0, 32.0),
)
AWAY = (
    ("away-1", 1, "P. Singh", "GK", 98.0, 34.0),
    ("away-2", 2, "Y. Ito", "RB", 76.0, 11.0),
    ("away-4", 4, "O. Grant", "CB", 81.0, 25.0),
    ("away-5", 5, "B. Rossi", "CB", 82.0, 43.0),
    ("away-3", 3, "I. Salim", "LB", 75.0, 57.0),
    ("away-6", 6, "C. Bell", "DM", 65.0, 28.0),
    ("away-8", 8, "F. Marin", "CM", 57.0, 39.0),
    ("away-10", 10, "A. Karim", "AM", 48.0, 46.0),
    ("away-7", 7, "V. Sousa", "RW", 39.0, 12.0),
    ("away-11", 11, "M. Fox", "LW", 41.0, 59.0),
    ("away-9", 9, "G. King", "ST", 35.0, 34.0),
)


def seed_synthetic_fixture(db: Session) -> None:
    if db.get(Workspace, WORKSPACE_ID):
        return
    workspace = Workspace(
        id=WORKSPACE_ID,
        name="Synthetic development workspace",
        retention_policy={"fixture": True, "production_use": False},
    )
    user = User(id=USER_ID, subject="dev-owner", display_name="Local owner")
    db.add_all(
        [
            workspace,
            user,
            Membership(
                id="sample-membership",
                workspace_id=WORKSPACE_ID,
                user_id=USER_ID,
                role=Role.OWNER,
            ),
        ]
    )
    match = Match(
        id=MATCH_ID,
        workspace_id=WORKSPACE_ID,
        provider="synthetic_test_fixture",
        source_match_id="fixture-rivermouth-northstar-v1",
        source_hash="0" * 64,
        revision=1,
        competition="Synthetic CI League",
        kickoff_utc=datetime(2026, 1, 1, 19, 30, tzinfo=UTC),
        home_team="Rivermouth FC",
        away_team="Northstar Athletic",
        pitch_length_m=105.0,
        pitch_width_m=68.0,
        source_metadata={
            "synthetic_test_fixture": True,
            "license": "generated for OmniPitch tests; not a real match",
            "clock_convention": "period_relative_ms",
        },
        quality_summary={
            "tracking_coverage": 1.0,
            "pose_coverage": 0.0,
            "observed_rate_hz": 10,
            "warnings": ["Synthetic fixture", "Pose-driven orientation must abstain"],
        },
        capabilities=[Capability.EVENTS.value, Capability.TRACKING.value],
        import_status=JobStatus.SUCCEEDED,
    )
    db.add(match)
    for team_id, rows in (("rivermouth", HOME), ("northstar", AWAY)):
        for player_id, shirt_no, _name, role, _x, _y in rows:
            db.add(
                RosterEntry(
                    match_id=MATCH_ID,
                    player_id=player_id,
                    provider_player_id=player_id,
                    team_id=team_id,
                    shirt_no=shirt_no,
                    role=role,
                    active_intervals=[{"period": 1, "start_ms": 0, "end_ms": 2_700_000}],
                )
            )

    # A 10 Hz, 24-second causal test window. Coordinates are deterministic and
    # stored as center-origin metres, never presented as provider measurements.
    all_players = (*HOME, *AWAY)
    for frame_index in range(241):
        t_ms = 1_864_000 + frame_index * 100
        seconds = frame_index / 10
        for index, (player_id, _number, _name, _role, x, y) in enumerate(all_players):
            source_x = x + sin(seconds * 0.26 + index * 0.47) * (1.2 + (index % 3) * 0.6)
            source_y = y + cos(seconds * 0.19 + index * 0.41) * (1.0 + (index % 2) * 0.55)
            db.add(
                TrackingFrame(
                    match_id=MATCH_ID,
                    period=1,
                    t_ms=t_ms,
                    entity_id=player_id,
                    entity_type="player",
                    x_m=source_x - 52.5,
                    y_m=34.0 - source_y,
                    observed=True,
                    interpolated=False,
                    quality=1.0,
                )
            )
        db.add(
            TrackingFrame(
                match_id=MATCH_ID,
                period=1,
                t_ms=t_ms,
                entity_id="ball",
                entity_type="ball",
                x_m=sin(seconds * 0.3) * 4.0,
                y_m=9.0 + cos(seconds * 0.21) * 2.0,
                z_m=0.0,
                observed=True,
                interpolated=False,
                quality=1.0,
            )
        )

    events = (
        ("event-3104000", 1_864_000, "reception", "home-8", "home-11", "controlled"),
        ("event-3106400", 1_866_400, "pressure", "away-8", None, "applied"),
        ("event-3108100", 1_868_100, "pass", "home-8", "home-11", "completed"),
        ("event-3110800", 1_870_800, "reception", "home-11", "home-10", "controlled"),
        ("event-3113200", 1_873_200, "pass", "home-11", "home-10", "completed"),
        ("event-3115900", 1_875_900, "pressure", "away-6", None, "applied"),
    )
    for event_id, start_ms, event_type, actor, receiver, outcome in events:
        db.add(
            Event(
                id=event_id,
                match_id=MATCH_ID,
                provider_event_id=event_id,
                period=1,
                start_ms=start_ms,
                end_ms=start_ms + 200,
                event_type=event_type,
                actor_id=actor,
                receiver_id=receiver,
                outcome=outcome,
                source="synthetic_test_fixture",
                confidence=1.0,
                eligibility={"tracking": True, "pose": False, "reasons": ["pose_unavailable"]},
            )
        )
    db.add(
        AnalysisRun(
            id=RUN_ID,
            workspace_id=WORKSPACE_ID,
            match_id=MATCH_ID,
            model_version="geometric-baseline-0.4",
            feature_version="causal-features-0.3",
            config_hash="1" * 64,
            input_hash="0" * 64,
            config={"lookback_s": 3.0, "synthetic_test_fixture": True},
            status=RunStatus.SUCCEEDED,
            artifact_uri=None,
        )
    )
    db.add(
        Decision(
            id=DECISION_ID,
            workspace_id=WORKSPACE_ID,
            run_id=RUN_ID,
            event_id="event-3104000",
            decision_t_ms=1_868_000,
            player_id="home-8",
            capability=Capability.TRACKING,
            eligibility={
                "pass_geometry": {"eligible": True, "coverage": 1.0},
                "pose_visibility": {"eligible": False, "reason": "pose_unavailable", "coverage": 0.0},
            },
            actual_action={"type": "pass", "receiver_id": "home-11", "outcome": "completed"},
            metrics={
                "alternatives": [
                    {
                        "action": {"type": "ground_pass", "receiver_id": "home-11"},
                        "geometric_feasibility": {
                            "value": 0.78,
                            "unit": "relative_score",
                            "estimate_type": "estimated",
                            "interval": [0.68, 0.85],
                            "model_version": "geometric-baseline-0.4",
                            "coverage": 1.0,
                            "eligible": True,
                        },
                    }
                ],
                "visibility": {"status": "insufficient_data", "reason": "pose_unavailable"},
                "scan_value": None,
            },
            uncertainty={"kind": "sensitivity_interval", "calibrated": False},
            evidence_ids=["frames:1:1864000:1868000", "event:event-3108100"],
            warnings=[
                "Synthetic test fixture; values are not athlete assessments",
                "Geometric feasibility is not calibrated pass-completion probability",
                "Pose-driven visibility and scan value abstained",
            ],
        )
    )
    db.commit()


def fixture_exists(db: Session) -> bool:
    return db.scalar(select(Workspace.id).where(Workspace.id == WORKSPACE_ID)) is not None
