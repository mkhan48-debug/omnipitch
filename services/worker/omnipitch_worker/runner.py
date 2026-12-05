from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from .models import JobError, JobKind, JobRecord, JobStatus
from .queue import JobRepository, QueueBackend

logger = logging.getLogger(__name__)


class RetryableJobError(RuntimeError):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class PermanentJobError(RuntimeError):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


@dataclass(slots=True)
class JobExecutionContext:
    repository: JobRepository
    job_id: str

    async def heartbeat(self, progress: float) -> JobRecord:
        job = await self.repository.get(self.job_id)
        if not job:
            raise PermanentJobError("job_missing", "job disappeared during execution")
        if job.requested_cancel:
            raise asyncio.CancelledError
        updated = job.with_progress(progress)
        return await self.repository.save(updated)

    async def cancellation_requested(self) -> bool:
        job = await self.repository.get(self.job_id)
        return bool(job and job.requested_cancel)


JobHandler = Callable[[JobRecord, JobExecutionContext], Awaitable[dict[str, Any]]]


class WorkerRunner:
    def __init__(
        self,
        repository: JobRepository,
        queue: QueueBackend,
        handlers: Mapping[JobKind, JobHandler],
        worker_id: str | None = None,
    ) -> None:
        self.repository = repository
        self.queue = queue
        self.handlers = dict(handlers)
        self.worker_id = worker_id or f"worker-{uuid4()}"

    async def submit(self, job: JobRecord) -> JobRecord:
        created = await self.repository.create(job)
        await self.queue.enqueue(created.id)
        return created

    async def run_once(self, timeout_s: float = 1.0) -> bool:
        job_id = await self.queue.dequeue(timeout_s)
        if not job_id:
            return False
        job = await self.repository.get(job_id)
        if not job:
            logger.warning("dropping queue reference for unknown job %s", job_id)
            return True
        if job.requested_cancel and job.status is JobStatus.QUEUED:
            await self.repository.save(job.transition(JobStatus.CANCELLED))
            return True
        claimed = await self.repository.claim(job_id, self.worker_id)
        if not claimed:
            return True
        handler = self.handlers.get(claimed.kind)
        if not handler:
            await self._fail(
                claimed,
                JobError(
                    code="handler_unavailable",
                    message=f"no worker handler registered for {claimed.kind}",
                    retryable=False,
                ),
            )
            return True
        context = JobExecutionContext(self.repository, claimed.id)
        try:
            result = await handler(claimed, context)
            latest = await self.repository.get(claimed.id) or claimed
            if latest.requested_cancel:
                await self.repository.save(latest.transition(JobStatus.CANCELLED))
            else:
                await self.repository.save(
                    latest.transition(JobStatus.SUCCEEDED, result=result, error=None)
                )
        except asyncio.CancelledError:
            latest = await self.repository.get(claimed.id) or claimed
            await self.repository.save(latest.transition(JobStatus.CANCELLED))
        except RetryableJobError as exc:
            await self._fail(
                await self.repository.get(claimed.id) or claimed,
                JobError(exc.code, str(exc), True, exc.details),
            )
        except PermanentJobError as exc:
            await self._fail(
                await self.repository.get(claimed.id) or claimed,
                JobError(exc.code, str(exc), False, exc.details),
            )
        except Exception as exc:  # noqa: BLE001 - boundary captures unexpected failures
            logger.exception("unexpected failure in job %s", claimed.id)
            await self._fail(
                await self.repository.get(claimed.id) or claimed,
                JobError("unexpected_worker_error", str(exc), False),
            )
        return True

    async def _fail(self, job: JobRecord, error: JobError) -> None:
        if error.retryable and job.attempt < job.max_attempts:
            queued = job.transition(
                JobStatus.QUEUED,
                worker_id=None,
                heartbeat_at=None,
                error=error,
            )
            await self.repository.save(queued)
            await self.queue.enqueue(job.id)
            return
        failed = job.transition(JobStatus.FAILED, error=error)
        await self.repository.save(failed)
        await self.queue.dead_letter(job.id, error)

    async def run_forever(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            await self.run_once(timeout_s=1.0)
