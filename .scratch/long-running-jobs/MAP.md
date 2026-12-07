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

(none yet)

## Not yet specified

- SSE event format and progress update interval. Decide in the stream ticket, then record here or in that ticket.

## Out of scope

- Changes to `/api/exports`. It keeps its own spec.
- A jobs list endpoint (`GET /api/jobs`). Not requested.
- Authentication. The mock has none.
