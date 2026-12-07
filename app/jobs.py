"""In-memory manager for simulated long-running jobs (/api/jobs), driven by asyncio tasks."""

import asyncio
import random
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum

from app.clock import Clock, SystemClock
from app.config import Settings

# The time scale multiplies these values.
QUEUED_SECONDS_RANGE = (1.0, 2.0)
PROGRESS_STEPS = 100  # Number of progress updates in the running phase.


class JobStatus(StrEnum):
    queued = "queued"
    running = "running"
    done = "done"
    # The contract includes this status. The simulation does not fail jobs.
    failed = "failed"
    cancelled = "cancelled"


FINISHED_STATUSES = frozenset({JobStatus.done, JobStatus.failed, JobStatus.cancelled})


class JobNotFound(LookupError):
    """No job has this ID, or the TTL purge removed it."""


class JobNotCancellable(Exception):
    """The job is already finished (done, failed or cancelled)."""


@dataclass(frozen=True)
class Job:
    id: str
    status: JobStatus
    progress: int
    created_at: datetime
    error: str | None = None


class JobManager:
    def __init__(
        self,
        settings: Settings,
        clock: Clock | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._settings = settings
        self._clock = clock or SystemClock()
        self._rng = rng or random.Random()
        self._jobs: dict[str, Job] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._finished_at: dict[str, float] = {}

    def create(self) -> Job:
        """Start a new job. Call this from a running event loop."""
        self.purge()
        now = self._clock.time()
        job = Job(
            id=f"job_{uuid.uuid4().hex[:12]}",
            status=JobStatus.queued,
            progress=0,
            created_at=datetime.fromtimestamp(now, UTC),
        )
        self._jobs[job.id] = job

        scale = self._settings.job_time_scale
        queued_seconds = self._rng.uniform(*QUEUED_SECONDS_RANGE) * scale
        running_seconds = self._settings.effective_job_duration_seconds - queued_seconds
        task = asyncio.create_task(self._run(job.id, queued_seconds, running_seconds))
        self._tasks[job.id] = task
        task.add_done_callback(lambda _: self._tasks.pop(job.id, None))
        return job

    def get(self, job_id: str) -> Job:
        self.purge()
        try:
            return self._jobs[job_id]
        except KeyError:
            raise JobNotFound(job_id) from None

    def cancel(self, job_id: str) -> Job:
        """Cancel a queued or running job. A finished job raises JobNotCancellable."""
        job = self.get(job_id)
        if job.status in FINISHED_STATUSES:
            raise JobNotCancellable(job_id)
        task = self._tasks.get(job_id)
        if task is not None:
            task.cancel()
        self._update(job_id, status=JobStatus.cancelled)
        return self._jobs[job_id]

    def purge(self) -> int:
        """Remove jobs that finished at least JOB_TTL_SECONDS ago. Return how many."""
        cutoff = self._clock.time() - self._settings.job_ttl_seconds
        expired = [
            job_id for job_id, finished_at in self._finished_at.items() if finished_at <= cutoff
        ]
        for job_id in expired:
            del self._finished_at[job_id]
            del self._jobs[job_id]
        return len(expired)

    async def _run(self, job_id: str, queued_seconds: float, running_seconds: float) -> None:
        await self._clock.sleep(queued_seconds)
        started = self._clock.time()
        self._update(job_id, status=JobStatus.running)

        end = started + running_seconds
        tick = running_seconds / PROGRESS_STEPS
        while (remaining := end - self._clock.time()) > 0:
            await self._clock.sleep(min(tick, remaining))
            elapsed = self._clock.time() - started
            # Only the done state shows 100. A running job shows 99 or less.
            self._update(job_id, progress=min(99, int(elapsed * 100 / running_seconds)))

        self._update(job_id, status=JobStatus.done, progress=100)

    def _update(
        self, job_id: str, *, status: JobStatus | None = None, progress: int | None = None
    ) -> None:
        job = self._jobs[job_id]
        if job.status in FINISHED_STATUSES:
            return  # A finished job does not change again.
        job = replace(
            job,
            status=status or job.status,
            progress=job.progress if progress is None else max(job.progress, progress),
        )
        self._jobs[job_id] = job
        if job.status in FINISHED_STATUSES:
            self._finished_at[job_id] = self._clock.time()

    async def aclose(self) -> None:
        """Stop every job task. Call this at application shutdown."""
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks.clear()
