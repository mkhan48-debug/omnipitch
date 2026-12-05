from __future__ import annotations

from typing import Any

from .models import JobRecord
from .runner import JobExecutionContext, PermanentJobError


async def explicit_unavailable_handler(
    job: JobRecord, context: JobExecutionContext
) -> dict[str, Any]:
    """Fail honestly when an external adapter/model has not been configured."""

    await context.heartbeat(0.05)
    raise PermanentJobError(
        "capability_unavailable",
        "this job requires a configured provider adapter or model artifact",
        {
            "job_kind": job.kind,
            "required_configuration": job.payload.get("required_configuration", []),
        },
    )


async def deterministic_fixture_handler(
    job: JobRecord, context: JobExecutionContext
) -> dict[str, Any]:
    """Handler used only for health checks and explicitly synthetic fixtures."""

    if not job.payload.get("synthetic_test_fixture"):
        raise PermanentJobError(
            "synthetic_label_required",
            "fixture handler refuses payloads not labeled synthetic_test_fixture",
        )
    await context.heartbeat(0.5)
    await context.heartbeat(0.9)
    return {
        "status": "fixture_processed",
        "synthetic_test_fixture": True,
        "input_reference": job.payload.get("input_reference"),
    }
