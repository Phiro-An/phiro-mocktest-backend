---
title: 006 API docs and contract note
type: wayfinder:task
mode: HITL
blocked-by: 005-tests-and-concurrency
status: open
---

## Question

Finish the documentation for the new endpoints, and decide how to record the contract.

- Confirm `/docs` shows all four endpoints with response examples.
- Decide with the user: `CLAUDE.md` says contract changes need sign-off. Adding `/api/jobs` does not change existing endpoints. Ask the user whether to add the new endpoints to the API contract table in `CLAUDE.md`. Do not edit `CLAUDE.md` without that answer.
- Run `uv run ruff check . && uv run ruff format .`.

Done when: the user has answered the `CLAUDE.md` question, and the lint and test runs pass.
