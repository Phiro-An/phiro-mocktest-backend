---
title: 001 Job manager and time settings
type: wayfinder:task
mode: AFK
blocked-by: none
status: closed
---

## Question

Build the in-memory job manager that all endpoints use.

- Add settings: `JOB_DURATION_SECONDS` (default 60, minimum 45 for the service), and a test-only time scale (for example `JOB_TIME_SCALE`) that can go below 45 for tests.
- Use an injectable clock, as `CLAUDE.md` requires. Never sleep for real in tests.
- Job lifecycle: `queued` (1–2 s) → `running` → `done` | `failed` | `cancelled`.
- `progress` is an integer 0–100 and never decreases.
- Support many jobs at the same time, using `asyncio` tasks.
- `cancel(job_id)` implements the rules in the map.
- Store jobs in an in-memory dict. Remove finished jobs after `JOB_TTL_SECONDS`.
- Decide: the failure path. The simulation has no real error, so `failed` only exists in the enum. Do not add a random failure rate unless a later ticket needs it.

Done when: unit tests cover the lifecycle, progress rules, cancel rules, the 45-second floor, and TTL purge. No test sleeps for real.
