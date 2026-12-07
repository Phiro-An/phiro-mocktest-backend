---
title: 004 Live status stream over SSE
type: wayfinder:task
mode: AFK
blocked-by: 001-job-manager
status: closed
---

## Question

Add `GET /api/jobs/{job_id}/events`, which streams job status over Server-Sent Events.

- Content type `text/event-stream`. Send `Cache-Control: no-store`.
- Send one event now, then one event for each progress change or status change.
- Close the stream when the job reaches `done`, `failed`, or `cancelled`.
- Unknown ID → 404 before the stream starts.
- Decide and record: the event shape (for example `event: progress` with JSON `{job_id, status, progress}`), and the update interval (for example every 1 s).
- Do not use `time.sleep`. Use `asyncio`.

Done when: a test reads the stream from start to the terminal event (with the test time scale) and checks the event order, and a test covers 404.
