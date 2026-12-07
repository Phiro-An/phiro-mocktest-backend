---
title: 002 POST and GET job endpoints
type: wayfinder:task
mode: AFK
blocked-by: 001-job-manager
status: closed
---

## Question

Add the start and read endpoints, with Pydantic v2 schemas and the shared error format.

- `POST /api/jobs`: returns 202 and `{job_id}`. The request body is empty, or an optional `label` string (decision: accept `label`, max 100 characters).
- `GET /api/jobs/{job_id}`: returns `{job_id, status, progress, created_at, error}`.
- Unknown ID → 404 with `{"error": {"code", "message"}}`.
- Every endpoint has `summary`, `description`, and a response example for `/docs`.
- Confirm `/api/*` responses send `Cache-Control: no-store`.

Done when: tests cover the 202 response, GET progress over time (with the test time scale), and 404 in the shared error format.
