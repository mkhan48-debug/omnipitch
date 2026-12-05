"""Canonical football schema.

The dataclasses here are intentionally small enough to use in unit tests and
streaming adapters.  Persistence layers may mirror them with ORM models, but
the scientific code depends only on these provider-neutral types.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from math import isfinite
from typing import Any


class EstimateType(StrEnum):
    MEASURED = "measured"
    ESTIMATED = "estimated"
    SIMULATED = "simulated"
    MISSING = "missing"


class CapabilityTier(StrEnum):
    EVENTS = "A_events"
    TRACKING = "B_tracking_events"
    POSE = "C_pose_tracking_events"
    OBSERVATION_LABELS = "D_observation_labels"


class EntityType(StrEnum):
    PLAYER = "player"
    BALL = "ball"
    OFFICIAL = "official"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class EvidenceMetadata:
    """Provenance and uncertainty attached to every derived result."""

    estimate_type: EstimateType
    model_version: str
    coverage: float | None
    eligible: bool
    reason: str | None = None
    evidence_ids: tuple[str, ...] = ()
    assumptions: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.coverage is not None and not 0.0 <= self.coverage <= 1.0:
            raise ValueError("coverage must be within [0, 1] or None")
        if self.eligible and self.estimate_type is EstimateType.MISSING:
            raise ValueError("a missing estimate cannot be eligible")
        if not self.model_version:
            raise ValueError("model_version is required")


@dataclass(frozen=True, slots=True)
class MetricEstimate:
    """A value whose semantics and limitations are explicit.

    ``value`` remains ``None`` when evidence is insufficient.  Intervals use
    the same unit as the value and do not imply calibrated confidence unless
    the caller's model card says so.
    """

    name: str
    value: float | None
    unit: str
    evidence: EvidenceMetadata
    interval: tuple[float, float] | None = None
    uncertainty_kind: str | None = None

    def __post_init__(self) -> None:
        if not self.name or not self.unit:
            raise ValueError("metric name and unit are required")
        if self.value is not None and not isfinite(self.value):
            raise ValueError("metric value must be finite or None")
        if self.interval is not None:
            low, high = self.interval
            if not isfinite(low) or not isfinite(high) or low > high:
                raise ValueError("interval must contain ordered finite values")
            if self.value is not None and not low <= self.value <= high:
                raise ValueError("interval must contain value")
        if self.value is None and self.evidence.eligible:
            raise ValueError("eligible metrics require a value")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class MatchMetadata:
    id: str
    workspace_id: str
    provider: str
    source_match_id: str
    kickoff_utc: str
    home_team: str
    away_team: str
    pitch_length_m: float
    pitch_width_m: float
    revision: int
    source_hash: str

    def __post_init__(self) -> None:
        if self.pitch_length_m <= 0 or self.pitch_width_m <= 0:
            raise ValueError("pitch dimensions must be positive")
        if self.revision < 1:
            raise ValueError("revision starts at 1")
        if not self.source_hash:
            raise ValueError("source_hash is required")


@dataclass(frozen=True, slots=True)
class TrackingSample:
    match_id: str
    period: int
    t_ms: int
    entity_id: str
    entity_type: EntityType
    x_m: float | None
    y_m: float | None
    z_m: float | None = None
    observed: bool = True
    interpolated: bool = False
    quality: float | None = None

    def __post_init__(self) -> None:
        if self.period < 1 or self.t_ms < 0:
            raise ValueError("period must be >=1 and t_ms must be >=0")
        for value in (self.x_m, self.y_m, self.z_m, self.quality):
            if value is not None and not isfinite(value):
                raise ValueError("numeric fields must be finite or None")
        if self.quality is not None and not 0 <= self.quality <= 1:
            raise ValueError("quality must be within [0, 1]")
        if self.interpolated and self.observed:
            raise ValueError("a sample cannot be both observed and interpolated")

    @property
    def has_position(self) -> bool:
        return self.x_m is not None and self.y_m is not None


@dataclass(frozen=True, slots=True)
class PlayerState:
    player_id: str
    team_id: str
    x_m: float | None
    y_m: float | None
    vx_mps: float | None = None
    vy_mps: float | None = None
    active: bool = True
    observed: bool = True

    @property
    def has_position(self) -> bool:
        return self.x_m is not None and self.y_m is not None


@dataclass(frozen=True, slots=True)
class TrackingFrame:
    match_id: str
    period: int
    t_ms: int
    players: tuple[PlayerState, ...]
    ball_x_m: float | None
    ball_y_m: float | None
    ball_vx_mps: float | None = None
    ball_vy_mps: float | None = None

    def __post_init__(self) -> None:
        if self.t_ms < 0 or self.period < 1:
            raise ValueError("invalid frame clock")
        ids = [player.player_id for player in self.players]
        if len(ids) != len(set(ids)):
            raise ValueError("player IDs must be unique within a frame")

    @property
    def has_ball(self) -> bool:
        return self.ball_x_m is not None and self.ball_y_m is not None


@dataclass(frozen=True, slots=True)
class FootballEvent:
    event_id: str
    match_id: str
    period: int
    start_ms: int
    end_ms: int
    event_type: str
    actor_id: str | None
    receiver_id: str | None
    outcome: str | None
    source: str
    confidence: float | None
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.start_ms < 0 or self.end_ms < self.start_ms:
            raise ValueError("invalid event time range")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be within [0, 1]")
