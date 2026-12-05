from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from datetime import UTC, datetime
from typing import Protocol

from .models import JobError, JobRecord, JobStatus


class JobRepository(Protocol):
    async def create(self, job: JobRecord) -> JobRecord: ...

    async def get(self, job_id: str) -> JobRecord | None: ...

    async def claim(self, job_id: str, worker_id: str) -> JobRecord | None: ...

    async def save(self, job: JobRecord) -> JobRecord: ...


class QueueBackend(Protocol):
    async def enqueue(self, job_id: str) -> None: ...

    async def dequeue(self, timeout_s: float = 1.0) -> str | None: ...

    async def dead_letter(self, job_id: str, error: JobError) -> None: ...


class InMemoryJobRepository:
    """Deterministic repository for tests and local single-process development."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = asyncio.Lock()

    async def create(self, job: JobRecord) -> JobRecord:
        async with self._lock:
            if job.id in self._jobs:
                raise ValueError(f"duplicate job id: {job.id}")
            self._jobs[job.id] = deepcopy(job)
            return deepcopy(job)

    async def get(self, job_id: str) -> JobRecord | None:
        async with self._lock:
            job = self._jobs.get(job_id)
            return deepcopy(job) if job else None

    async def claim(self, job_id: str, worker_id: str) -> JobRecord | None:
        async with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.status is not JobStatus.QUEUED or job.requested_cancel:
                return None
            claimed = job.transition(
                JobStatus.RUNNING,
                attempt=job.attempt + 1,
                worker_id=worker_id,
                heartbeat_at=datetime.now(UTC),
                error=None,
            )
            self._jobs[job_id] = claimed
            return deepcopy(claimed)

    async def save(self, job: JobRecord) -> JobRecord:
        async with self._lock:
            if job.id not in self._jobs:
                raise KeyError(job.id)
            self._jobs[job.id] = deepcopy(job)
            return deepcopy(job)


class InMemoryQueue:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self.dead_letters: list[tuple[str, JobError]] = []

    async def enqueue(self, job_id: str) -> None:
        await self._queue.put(job_id)

    async def dequeue(self, timeout_s: float = 1.0) -> str | None:
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=timeout_s)
        except TimeoutError:
            return None

    async def dead_letter(self, job_id: str, error: JobError) -> None:
        self.dead_letters.append((job_id, error))


class RedisQueue:
    """Small Redis list/dead-letter adapter; import is deferred for optional installs."""

    def __init__(self, redis_url: str, namespace: str = "omnipitch") -> None:
        try:
            from redis.asyncio import from_url
        except ImportError as exc:  # pragma: no cover - depends on optional service
            raise RuntimeError("install the 'redis' package to use RedisQueue") from exc
        self._redis = from_url(redis_url, decode_responses=True)
        self._queue_key = f"{namespace}:jobs"
        self._dead_key = f"{namespace}:dead_letters"

    async def enqueue(self, job_id: str) -> None:
        await self._redis.rpush(self._queue_key, job_id)

    async def dequeue(self, timeout_s: float = 1.0) -> str | None:
        result = await self._redis.blpop(self._queue_key, timeout=max(1, int(timeout_s)))
        return result[1] if result else None

    async def dead_letter(self, job_id: str, error: JobError) -> None:
        await self._redis.rpush(
            self._dead_key,
            json.dumps(
                {
                    "job_id": job_id,
                    "code": error.code,
                    "message": error.message,
                    "retryable": error.retryable,
                    "details": error.details,
                },
                sort_keys=True,
            ),
        )
