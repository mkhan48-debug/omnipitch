from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ImportManifest(StrictModel):
    provider: str = Field(min_length=1, max_length=80)
    source_match_id: str = Field(min_length=1, max_length=160)
    source_hash: str = Field(pattern=r"^[a-fA-F0-9]{32,128}$")
    source_asset_key: str = Field(min_length=1, max_length=500)
    schema_version: str = Field(min_length=1, max_length=80)
    kickoff_utc: datetime
    competition: str | None = Field(default=None, max_length=160)
    home_team: str = Field(min_length=1, max_length=160)
    away_team: str = Field(min_length=1, max_length=160)
    pitch_length_m: float = Field(default=105.0, ge=90, le=120)
    pitch_width_m: float = Field(default=68.0, ge=45, le=90)
    attribution: str = Field(min_length=1, max_length=1000)
    authorized: bool
    terms_confirmed: bool
    create_revision: bool = False

    @field_validator("source_asset_key")
    @classmethod
    def safe_object_key(cls, value: str) -> str:
        lowered = value.lower()
        if lowered.startswith(("http://", "https://", "file://")) or value.startswith(("/", "~")):
            raise ValueError("source_asset_key must be an internal staged object key")
        if any(part in {"", ".", ".."} for part in value.split("/")):
            raise ValueError("source_asset_key contains an unsafe path segment")
        return value

    @model_validator(mode="after")
    def permission_confirmed(self) -> ImportManifest:
        if not self.authorized or not self.terms_confirmed:
            raise ValueError("authorization and applicable terms must be confirmed")
        return self


class AnalysisCreate(StrictModel):
    model_version: str = Field(default="geometric-baseline-0.4", min_length=1, max_length=120)
    feature_version: str = Field(default="causal-features-0.3", min_length=1, max_length=120)
    lookback_s: float = Field(default=3.0, ge=0.5, le=10.0)
    pass_speed_mps: float = Field(default=18.0, ge=8.0, le=35.0)
    orientation_source: Literal["pose", "movement_proxy", "none"] = "none"
    seed: int = Field(default=42, ge=0, le=2_147_483_647)


class ScenarioCreate(StrictModel):
    changed_action: dict[str, Any] | None = None
    changed_observation: dict[str, Any] | None = None
    reaction_time_s: float = Field(default=0.65, ge=0.2, le=1.5)
    pass_speed_mps: float = Field(default=18.0, ge=8.0, le=35.0)
    scan_angle_deg: float = Field(default=0.0, ge=-120.0, le=120.0)
    scan_duration_s: float = Field(default=0.45, ge=0.1, le=1.5)
    rollout_count: int = Field(default=64, ge=8, le=256)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)

    @model_validator(mode="after")
    def has_change(self) -> ScenarioCreate:
        if self.changed_action is None and self.changed_observation is None:
            raise ValueError("at least one changed action or observation is required")
        return self


class BookmarkCreate(StrictModel):
    workspace_id: str = Field(min_length=1, max_length=36)
    match_id: str = Field(min_length=1, max_length=36)
    decision_id: str | None = Field(default=None, max_length=36)
    sequence_start_ms: int = Field(ge=0)
    sequence_end_ms: int = Field(ge=0)
    tags: list[str] = Field(default_factory=list, max_length=20)
    comment: str | None = Field(default=None, max_length=4000)
    evidence_state: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def valid_window(self) -> BookmarkCreate:
        if self.sequence_end_ms < self.sequence_start_ms:
            raise ValueError("sequence_end_ms must not precede sequence_start_ms")
        if self.sequence_end_ms - self.sequence_start_ms > 120_000:
            raise ValueError("bookmark windows are limited to 120 seconds")
        return self


class AssignmentCreate(StrictModel):
    workspace_id: str = Field(min_length=1, max_length=36)
    bookmark_id: str = Field(min_length=1, max_length=36)
    assignee_id: str = Field(min_length=1, max_length=120)
    prompt: str = Field(min_length=1, max_length=4000)
    due_at: datetime | None = None


class AttemptCreate(StrictModel):
    selected_action: dict[str, Any]
    response_time_ms: int = Field(ge=0, le=3_600_000)
    self_reflection: str | None = Field(default=None, max_length=4000)


class ReportCreate(StrictModel):
    workspace_id: str = Field(min_length=1, max_length=36)
    report_type: Literal["evidence_html", "evidence_csv", "player_summary"]
    filters: dict[str, Any] = Field(default_factory=dict)
    version: str = Field(default="report-0.4", min_length=1, max_length=80)


class JobAccepted(BaseModel):
    job_id: str
    status: str
    reused: bool = False
