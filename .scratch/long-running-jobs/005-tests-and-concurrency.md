---
title: 005 Integration tests for jobs and concurrency
type: wayfinder:task
mode: AFK
blocked-by: 002-start-and-read-endpoints, 003-cancel-endpoint, 004-sse-status-stream
status: closed
---

## Question

Add end-to-end tests that cover the feature as a client sees it.

- Full lifecycle: start, poll until `done`, with the test time scale.
- Several jobs running at once. Each has its own progress. Cancelling one does not affect the others.
- Cancel while running, then the stream sends `cancelled` and closes.
- 409 on cancel of a finished job. 404 on unknown IDs. 422 on a bad `label`.
- Shared error format for 404, 409, 422, and 429.
- Confirm the 45-second floor applies to the service setting.

Done when: `uv run pytest -q` passes and the whole test run takes seconds, not minutes.
