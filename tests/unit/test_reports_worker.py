from __future__ import annotations

import pytest
from omnipitch_worker.handlers import deterministic_fixture_handler
from omnipitch_worker.models import JobKind, JobRecord, JobStatus
from omnipitch_worker.queue import InMemoryJobRepository, InMemoryQueue
from omnipitch_worker.runner import WorkerRunner
from reports import EvidenceMoment, render_evidence_csv, render_evidence_html


def test_report_escapes_user_content() -> None:
    moment = EvidenceMoment("m", "match", 1, 100, "p", "<script>", "safe & clear", "estimated", "v1", ("frame:1",))
    html = render_evidence_html([moment], title="Review", provenance="fixture", report_version="1")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert render_evidence_csv([moment]).startswith("moment_id,match_id")


@pytest.mark.asyncio
async def test_worker_state_machine_processes_labeled_fixture() -> None:
    repository = InMemoryJobRepository()
    queue = InMemoryQueue()
    runner = WorkerRunner(repository, queue, {JobKind.IMPORT_MATCH: deterministic_fixture_handler})
    job = JobRecord(JobKind.IMPORT_MATCH, "workspace", {"synthetic_test_fixture": True})
    await runner.submit(job)
    assert await runner.run_once()
    completed = await repository.get(job.id)
    assert completed and completed.status is JobStatus.SUCCEEDED
    assert completed.progress == 1
