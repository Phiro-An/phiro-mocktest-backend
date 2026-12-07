"""Tests for the job endpoints `POST /api/jobs`, `GET /api/jobs/{job_id}` and
`POST /api/jobs/{job_id}/cancel`.

The tests send requests to the app through the HTTP interface.
The app uses `FakeClock` and a small time scale. No test uses real time.
"""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from app.config import Settings
from app.jobs import JobStatus
from app.main import create_app
from tests.fake_clock import START, FakeClock

pytestmark = pytest.mark.anyio

TIME_SCALE = 0.01


def make_settings(tmp_path: Path) -> Settings:
    """Make the settings for the test app. The settings use the test time scale."""
    return Settings(asset_dir=tmp_path / "assets", job_time_scale=TIME_SCALE)


@pytest.fixture
def anyio_backend() -> str:
    """Run the async tests on asyncio, because the job manager uses asyncio tasks."""
    return "asyncio"


@pytest.fixture
def clock() -> FakeClock:
    """Give a manual clock. Only the test increases the time."""
    return FakeClock()


@pytest.fixture
async def api(tmp_path: Path, clock: FakeClock) -> AsyncIterator[FastAPI]:
    """Make an app with the fake clock and the test time scale.

    After the test, stop all job tasks.
    """
    app = create_app(make_settings(tmp_path), clock=clock)
    yield app
    await app.state.jobs.aclose()


@pytest.fixture
async def client(api: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    """Give an HTTP client that sends requests to the app in the same event loop."""
    transport = httpx.ASGITransport(app=api)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_post_returns_202_and_a_job_id(client: httpx.AsyncClient) -> None:
    """A POST with no body starts a job. The response is 202 with only the job ID."""
    r = await client.post("/api/jobs")
    assert r.status_code == 202
    body = r.json()
    assert set(body) == {"job_id"}
    assert body["job_id"].startswith("job_")
    assert r.headers["cache-control"] == "no-store"


async def test_post_accepts_a_label_of_100_characters(client: httpx.AsyncClient) -> None:
    """A POST with a `label` of 100 characters starts a job."""
    r = await client.post("/api/jobs", json={"label": "x" * 100})
    assert r.status_code == 202


async def test_post_rejects_a_label_longer_than_100_characters(
    client: httpx.AsyncClient,
) -> None:
    """A POST with a `label` of 101 characters returns 422 in the shared error format."""
    r = await client.post("/api/jobs", json={"label": "x" * 101})
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "validation_error"
    assert "body.label" in error["message"]
    assert r.headers["cache-control"] == "no-store"


async def test_get_shows_a_new_job_as_queued(client: httpx.AsyncClient) -> None:
    """A GET immediately after the POST shows the job as `queued` with progress 0.

    `created_at` is the start time of the fake clock.
    """
    job_id = (await client.post("/api/jobs")).json()["job_id"]

    r = await client.get(f"/api/jobs/{job_id}")
    assert r.status_code == 200
    assert r.json() == {
        "job_id": job_id,
        "status": "queued",
        "progress": 0,
        "created_at": datetime.fromtimestamp(START, UTC).isoformat().replace("+00:00", "Z"),
        "error": None,
    }
    assert r.headers["cache-control"] == "no-store"


async def test_get_shows_progress_over_time(
    client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """GET shows that the job status changes from `queued` to `running` to `done`.

    The progress increases while the job runs. It is 100 when the job is done.
    """
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]

    async def read() -> dict[str, object]:
        """Read the job with a GET request and return the response body."""
        return (await client.get(f"/api/jobs/{job_id}")).json()

    await clock.advance(job_seconds / 2)
    middle = await read()
    assert middle["status"] == "running"
    assert 0 < middle["progress"] < 100

    await clock.advance(job_seconds / 4)
    later = await read()
    assert later["status"] == "running"
    assert middle["progress"] < later["progress"] < 100

    await clock.advance(job_seconds)
    done = await read()
    assert done["status"] == "done"
    assert done["progress"] == 100
    assert done["error"] is None


async def test_get_unknown_job_returns_404_in_the_shared_error_format(
    client: httpx.AsyncClient,
) -> None:
    """A GET for an unknown job ID returns 404 with the shared error body."""
    r = await client.get("/api/jobs/job_doesnotexist")
    assert r.status_code == 404
    assert r.json() == {
        "error": {"code": "not_found", "message": "No job has the ID 'job_doesnotexist'."}
    }
    assert r.headers["cache-control"] == "no-store"


async def test_cancel_a_queued_job(
    client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """A request to cancel a `queued` job returns 200 with the job as `cancelled`.

    Then time continues. A GET shows that the job stays `cancelled` with progress 0.
    The job does not change to `running`.
    """
    job_id = (await client.post("/api/jobs")).json()["job_id"]

    r = await client.post(f"/api/jobs/{job_id}/cancel")
    assert r.status_code == 200
    body = r.json()
    assert body["job_id"] == job_id
    assert body["status"] == "cancelled"
    assert body["progress"] == 0
    assert body["error"] is None
    assert r.headers["cache-control"] == "no-store"

    await clock.advance(make_settings(tmp_path).effective_job_duration_seconds * 2)
    assert (await client.get(f"/api/jobs/{job_id}")).json() == body


async def test_cancel_a_running_job_stops_its_progress(
    client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """A request to cancel a `running` job returns 200 with the job as `cancelled`.

    Then time continues. The status stays `cancelled` and the progress does not change.
    """
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]
    await clock.advance(job_seconds / 2)
    assert (await client.get(f"/api/jobs/{job_id}")).json()["status"] == "running"

    r = await client.post(f"/api/jobs/{job_id}/cancel")
    assert r.status_code == 200
    cancelled = r.json()
    assert cancelled["status"] == "cancelled"
    assert 0 < cancelled["progress"] < 100

    await clock.advance(job_seconds * 2)
    assert (await client.get(f"/api/jobs/{job_id}")).json() == cancelled


@pytest.mark.parametrize("finished", ["done", "failed", "cancelled"])
async def test_cancel_a_finished_job_returns_409_in_the_shared_error_format(
    api: FastAPI,
    client: httpx.AsyncClient,
    clock: FakeClock,
    tmp_path: Path,
    finished: str,
) -> None:
    """A request to cancel a `done`, `failed` or `cancelled` job returns 409.

    The body uses the shared error format. The job does not change.
    The simulation does not fail jobs. For this reason, the test sets the `failed`
    status directly in the job manager.
    """
    job_id = (await client.post("/api/jobs")).json()["job_id"]
    if finished == "done":
        await clock.advance(make_settings(tmp_path).effective_job_duration_seconds * 2)
    elif finished == "failed":
        api.state.jobs._update(job_id, status=JobStatus.failed)
    else:
        assert (await client.post(f"/api/jobs/{job_id}/cancel")).status_code == 200
    before = (await client.get(f"/api/jobs/{job_id}")).json()
    assert before["status"] == finished

    r = await client.post(f"/api/jobs/{job_id}/cancel")
    assert r.status_code == 409
    assert r.json() == {
        "error": {
            "code": "conflict",
            "message": f"The job '{job_id}' is already {finished}. You cannot cancel it.",
        }
    }
    assert r.headers["cache-control"] == "no-store"
    assert (await client.get(f"/api/jobs/{job_id}")).json() == before


async def test_cancel_an_unknown_job_returns_404_in_the_shared_error_format(
    client: httpx.AsyncClient,
) -> None:
    """A request to cancel an unknown job ID returns 404 with the shared error body."""
    r = await client.post("/api/jobs/job_doesnotexist/cancel")
    assert r.status_code == 404
    assert r.json() == {
        "error": {"code": "not_found", "message": "No job has the ID 'job_doesnotexist'."}
    }
    assert r.headers["cache-control"] == "no-store"
