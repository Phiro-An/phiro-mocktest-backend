# Map: Long-running jobs (wayfinder:map)

## Destination

Working, tested endpoints in this repo that start, cancel, and monitor long-running jobs. Several jobs can run at the same time. Clients see live status over Server-Sent Events (SSE).

## Notes

- Execution is in scope for this map. Tickets are build tasks, not only decisions. (Override of the default planning-only rule, agreed by the user.)
- Skills to consult: `mattpocock-skills:tdd` for each build ticket. `domain-modeling` only if a term conflicts with `CLAUDE.md`.
- Use the default local-markdown tracker. Tickets live in this folder. Blocking is listed in each ticket's `blocked-by` line.
- Run `uv run ruff check . && uv run ruff format .` and `uv run pytest -q` before closing any ticket.
- Writing style: ASD-STE100 (short sentences, one instruction per sentence, active voice).

## Settled decisions (agreed with the user)

- New resource `/api/jobs`. The existing `/api/exports` spec is unchanged.
- Live status: SSE. Not WebSocket, not polling only.
- Job duration: about 60 seconds by default. The running service never goes below 45 seconds. Tests use a separate, lower time setting.
- Statuses: `queued`, `running`, `done`, `failed`, `cancelled` (from `CLAUDE.md`).
- Cancel: `queued` or `running` becomes `cancelled`. `done`, `failed`, or `cancelled` returns 409.
- No limit on concurrent jobs. In-memory state. One uvicorn worker.
- Finished jobs are removed after a time limit.

## Decisions so far

<!-- one line per closed ticket -->

- 001: `app/jobs.py` holds the `JobManager`, with an injectable clock (`app/clock.py`). `failed` is in the enum only. The simulation does not fail jobs, and there is no failure rate. Purge is lazy: it runs on each `create`, `get` and `cancel` call. `JOB_TIME_SCALE` (0 < scale ≤ 1) is for tests only. It multiplies all job times, so it can bring a job below the 45 s floor.
- 002: `app/routers/jobs.py` holds `POST /api/jobs` (202, `{job_id}`) and `GET /api/jobs/{job_id}`. The app keeps one `JobManager` in `app.state.jobs`. `create_app` accepts a `clock` for tests. `label` is validated (max 100 characters) but the service does not keep it. `error` is a string or `null`. Unknown ID gives 404 `not_found`. `error_example` in `app/errors.py` makes error examples for `/docs`.
- 003: `POST /api/jobs/{job_id}/cancel` returns 200 with the `cancelled` job. A finished job gives 409 `conflict` with the message "The job '<id>' is already <status>. You cannot cancel it." `JobNotCancellable` keeps the finished `status` for this message. Unknown ID gives 404 `not_found`, the same as GET. The 409 test for `failed` sets the status with the private `JobManager._update`, because the simulation does not fail jobs.
- 004: `GET /api/jobs/{job_id}/events` streams SSE. Each event is `event: status` with `data:` set to the same JSON as `GET /api/jobs/{job_id}`. There is no polling interval. `JobManager.watch` wakes on each change. A running job sends about one event for each percent, about every 0.5 s at the default duration. The first event is the current state. The stream closes after `done`, `failed` or `cancelled`. A slow reader skips to the latest state. The purge does not remove a job while a watcher reads it. Unknown ID gives 404 JSON before the stream starts. Clients must call `EventSource.close()` on a finished status, because the browser connects again when the stream closes. The response also sends `X-Accel-Buffering: no` for reverse proxies. The httpx ASGI transport buffers the full body, so the tests wait for `http.response.start` before they move the fake clock.

## Out of scope

- Changes to `/api/exports`. It keeps its own spec.
- A jobs list endpoint (`GET /api/jobs`). Not requested.
- Authentication. The mock has none.
