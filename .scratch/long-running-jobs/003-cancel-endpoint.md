---
title: 003 POST cancel endpoint
type: wayfinder:task
mode: AFK
blocked-by: 002-start-and-read-endpoints
status: closed
---

## Question

Add `POST /api/jobs/{job_id}/cancel`.

- `queued` or `running` → becomes `cancelled`. Returns 200 with the job.
- `done`, `failed`, or `cancelled` → 409 in the shared error format.
- Unknown ID → 404.
- Cancelling a running job stops its progress. Its status stays `cancelled`.

Done when: tests cover cancel while queued, cancel while running (progress stops), 409 for each finished state, and 404.
