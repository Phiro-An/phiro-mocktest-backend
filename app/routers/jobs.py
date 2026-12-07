"""Endpoints for the simulated long-running jobs under `/api/jobs`."""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request

from app.errors import ApiError, error_example
from app.jobs import JobManager, JobNotFound
from app.schemas import JobCreatedResponse, JobCreateRequest, JobResponse

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def get_job_manager(request: Request) -> JobManager:
    """Return the job manager of the application."""
    return request.app.state.jobs


JobManagerDep = Annotated[JobManager, Depends(get_job_manager)]


@router.post(
    "",
    status_code=202,
    response_model=JobCreatedResponse,
    summary="Start a job",
    description=(
        "Start a new simulated long-running job. The job starts as `queued`. "
        "Send no body, or send an optional `label` of 100 characters or fewer. "
        "Use the returned `job_id` with `GET /api/jobs/{job_id}` to read the job."
    ),
    responses={
        422: error_example(
            "The body is not valid.",
            "validation_error",
            "body.label: String should have at most 100 characters",
        )
    },
)
async def start_job(
    jobs: JobManagerDep,
    body: Annotated[JobCreateRequest | None, Body()] = None,
) -> JobCreatedResponse:
    """Start a job and return its ID.

    FastAPI validates the optional body. The service does not keep the label.
    """
    job = jobs.create()
    return JobCreatedResponse(job_id=job.id)


@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Read a job",
    description=(
        "Read the current status and progress of a job. "
        "`progress` is an integer from 0 to 100 and it never decreases. "
        "The service removes finished jobs after `JOB_TTL_SECONDS`."
    ),
    responses={
        404: error_example(
            "No job has this ID, or the service removed the finished job.",
            "not_found",
            "No job has the ID 'job_3f9a1c2b7d4e'.",
        )
    },
)
async def read_job(job_id: str, jobs: JobManagerDep) -> JobResponse:
    """Return the current state of one job.

    If no job has this ID, return 404 in the shared error format.
    """
    try:
        job = jobs.get(job_id)
    except JobNotFound:
        raise ApiError(404, "not_found", f"No job has the ID '{job_id}'.") from None
    return JobResponse.from_job(job)
