from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def terminal(self) -> bool:
        return self in {self.SUCCEEDED, self.FAILED, self.CANCELLED}


class JobKind(StrEnum):
    IMPORT_MATCH = "import_match"
    RUN_ANALYSIS = "run_analysis"
    RUN_SCENARIO = "run_scenario"
    GENERATE_REPORT = "generate_report"
    DELETE_MATCH = "delete_match"


_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
    JobStatus.RUNNING: {
        JobStatus.QUEUED,
        JobStatus.SUCCEEDED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
    },
    JobStatus.SUCCEEDED: set(),
    JobStatus.FAILED: set(),
    JobStatus.CANCELLED: set(),
}


@dataclass(frozen=True, slots=True)
class JobError:
    code: str
    message: str
    retryable: bool
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class JobRecord:
    kind: JobKind
    workspace_id: str
    payload: dict[str, Any]
    id: str = field(default_factory=lambda: str(uuid4()))
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    attempt: int = 0
    max_attempts: int = 3
    requested_cancel: bool = False
    worker_id: str | None = None
    result: dict[str, Any] | None = None
    error: JobError | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    heartbeat_at: datetime | None = None

    def transition(self, target: JobStatus, **changes: Any) -> JobRecord:
        if target not in _TRANSITIONS[self.status]:
            raise ValueError(f"invalid job transition: {self.status} -> {target}")
        progress = changes.pop("progress", self.progress)
        if not 0.0 <= progress <= 1.0:
            raise ValueError("progress must be between 0 and 1")
        if target is JobStatus.SUCCEEDED:
            progress = 1.0
        return replace(
            self,
            status=target,
            progress=progress,
            updated_at=datetime.now(UTC),
            **changes,
        )

    def with_progress(self, progress: float) -> JobRecord:
        if self.status is not JobStatus.RUNNING:
            raise ValueError("only running jobs may report progress")
        if progress < self.progress:
            raise ValueError("job progress cannot move backwards")
        if not 0.0 <= progress <= 1.0:
            raise ValueError("progress must be between 0 and 1")
        now = datetime.now(UTC)
        return replace(self, progress=progress, heartbeat_at=now, updated_at=now)

    def request_cancel(self) -> JobRecord:
        if self.status.terminal:
            return self
        return replace(self, requested_cancel=True, updated_at=datetime.now(UTC))
