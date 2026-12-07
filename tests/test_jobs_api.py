"""Tests for the job endpoints `POST /api/jobs`, `GET /api/jobs/{job_id}`,
`POST /api/jobs/{job_id}/cancel` and `GET /api/jobs/{job_id}/events`.

The tests send requests to the app through the HTTP interface.
The app uses `FakeClock` and a small time scale. No test uses real time.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from starlette.types import Message, Receive, Scope, Send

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


Event = tuple[str, dict[str, object]]  # (event name, JSON data)


def parse_events(text: str) -> list[Event]:
    """Split an SSE body into its events.

    Return one `(event name, JSON data)` pair for each event, in the order of the stream.
    """
    events: list[Event] = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((fields["event"], json.loads(fields["data"])))
    return events


StreamTask = asyncio.Task[tuple[httpx.Response, str]]


async def open_stream(api: FastAPI, job_id: str) -> StreamTask:
    """Open the event stream of a job in a separate task, and return the task.

    The httpx ASGI transport gives the response only after the stream closes.
    For this reason, a small ASGI wrapper sets `started` when the app starts the response.
    The function returns after that. Then the stream has its first state, and the test
    can move the fake clock.
    """
    started = asyncio.Event()

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        """Send the request to the API, and set `started` when the response starts."""

        async def send_and_mark(message: Message) -> None:
            """Send the message to the client. Set `started` after the response start."""
            await send(message)
            if message["type"] == "http.response.start":
                started.set()

        await api(scope, receive, send_and_mark)

    async def read() -> tuple[httpx.Response, str]:
        """Open the stream and read its full body."""
        transport = httpx.ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://test") as c,
            c.stream("GET", f"/api/jobs/{job_id}/events") as r,
        ):
            return r, "".join([chunk async for chunk in r.aiter_text()])

    task = asyncio.create_task(read())
    await asyncio.wait_for(started.wait(), timeout=5)
    return task


async def finish_stream(
    task: StreamTask, clock: FakeClock, step: float
) -> tuple[httpx.Response, list[Event]]:
    """Move the fake clock until the stream closes, and return the response and its events.

    The function moves the clock forward by `step` seconds at a time. It stops after
    1000 steps, so a stream that does not close makes the test fail and does not stop
    the test run.
    """
    for _ in range(1000):
        if task.done():
            break
        await clock.advance(step)
    assert task.done(), "The stream did not close."
    response, text = task.result()
    return response, parse_events(text)


async def test_events_stream_a_job_from_queued_to_done(
    api: FastAPI, client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """The stream sends the current state first, then each change, and closes after `done`.

    The response is an event stream with `Cache-Control: no-store`.
    All events are `status` events with the same body as `GET /api/jobs/{job_id}`.
    The first event shows `queued` with progress 0. The statuses change in the order
    `queued`, `running`, `done`. The progress increases at each event while the job runs,
    so no two events are the same. The last event shows `done` with progress 100.
    """
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]

    stream = await open_stream(api, job_id)
    r, events = await finish_stream(stream, clock, step=job_seconds / 50)

    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["cache-control"] == "no-store"
    assert {name for name, _ in events} == {"status"}
    bodies = [data for _, data in events]
    assert set(bodies[0]) == {"job_id", "status", "progress", "created_at", "error"}
    assert all(body["job_id"] == job_id for body in bodies)
    assert (bodies[0]["status"], bodies[0]["progress"]) == ("queued", 0)
    assert (bodies[-1]["status"], bodies[-1]["progress"]) == ("done", 100)

    statuses = [body["status"] for body in bodies]
    first_running = statuses.index("running")
    assert statuses == (
        ["queued"] * first_running + ["running"] * (len(statuses) - first_running - 1) + ["done"]
    )
    progress = [body["progress"] for body in bodies]
    assert progress == sorted(progress)
    assert len(events) > 10  # The stream shows progress while the job runs.
    pairs = [(body["status"], body["progress"]) for body in bodies]
    assert len(set(pairs)) == len(pairs)  # Each event shows a change.


async def test_events_stream_closes_after_a_cancel(
    api: FastAPI, client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """A cancel request while the stream is open makes the stream send `cancelled` and close.

    The last event is the same as the body of the cancel response.
    """
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]
    stream = await open_stream(api, job_id)
    await clock.advance(job_seconds / 2)

    cancelled = (await client.post(f"/api/jobs/{job_id}/cancel")).json()
    _, events = await finish_stream(stream, clock, step=job_seconds / 50)

    assert [data["status"] for _, data in events][-2:] == ["running", "cancelled"]
    assert events[-1][1] == cancelled


async def test_events_stream_closes_after_a_failure(
    api: FastAPI, client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """A job that changes to `failed` while the stream is open makes the stream close.

    The last event shows `failed`. The simulation does not fail jobs. For this reason,
    the test sets the `failed` status directly in the job manager.
    """
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]
    stream = await open_stream(api, job_id)
    await clock.advance(job_seconds / 2)

    api.state.jobs._update(job_id, status=JobStatus.failed)
    _, events = await finish_stream(stream, clock, step=job_seconds / 50)

    assert [data["status"] for _, data in events][-2:] == ["running", "failed"]


async def test_events_for_a_finished_job_send_one_event_and_close(
    api: FastAPI, client: httpx.AsyncClient, clock: FakeClock, tmp_path: Path
) -> None:
    """A stream for a job that is already `done` sends one `done` event, then it closes."""
    job_seconds = make_settings(tmp_path).effective_job_duration_seconds
    job_id = (await client.post("/api/jobs")).json()["job_id"]
    await clock.advance(job_seconds * 2)
    done = (await client.get(f"/api/jobs/{job_id}")).json()

    stream = await open_stream(api, job_id)
    _, events = await finish_stream(stream, clock, step=job_seconds / 50)

    assert events == [("status", done)]


async def test_events_for_an_unknown_job_returns_404_in_the_shared_error_format(
    client: httpx.AsyncClient,
) -> None:
    """A request for the events of an unknown job ID returns 404 before the stream starts.

    The body is JSON in the shared error format. It is not an event stream.
    """
    r = await client.get("/api/jobs/job_doesnotexist/events")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {
        "error": {"code": "not_found", "message": "No job has the ID 'job_doesnotexist'."}
    }
    assert r.headers["cache-control"] == "no-store"
