@AGENTS.md

# CLAUDE.md — Phiro Mock API

A FastAPI mock API for Phiro's frontend take-home test: a photo gallery (10,000 assets, virtual scrolling) and a 360° viewer (36 frames). Candidates build the frontend in React + TypeScript + Tailwind against this API. This is a **mock**: no auth, no database, and no real image processing on export.

Never add any customer data or customer images to this repo.

## Common commands

This project uses **uv** for Python, dependencies and virtualenv. Never use `pip install` or edit `requirements.txt`; dependencies live in `pyproject.toml` and `uv.lock` (both committed).

```bash
# Install / sync dependencies (Python 3.12, pinned in .python-version)
uv sync

# Add a dependency (runtime / dev-only)
uv add <package>
uv add --dev <package>

# Run in dev (requires the image library extracted into ./assets)
uv run uvicorn app.main:app --reload --port 8000

# Tests
uv run pytest -q

# Lint / format
uv run ruff check . && uv run ruff format .

# Run with Docker (the candidates' fallback option)
docker compose up --build

# Build manifest.json for the image library
uv run python scripts/build_manifest.py ./assets
```

The Dockerfile also installs with uv (`uv sync --frozen --no-dev`), so a dependency change must update `uv.lock` or the image build fails.

Auto-generated API docs: `http://localhost:8000/docs`.

## Project layout

```
app/
  main.py            # FastAPI app, CORS, middleware, routers, data loading at startup
  config.py          # Settings (pydantic-settings), reads environment variables
  data.py            # reads the manifest + generates 10,000 assets from a seed, kept in memory
  schemas.py         # Pydantic request/response models
  errors.py          # shared error format
  middleware.py      # ?delay=<ms>, rate limiting
  exports.py         # export job manager (in-memory, asyncio)
  routers/
    assets.py        # GET /api/assets
    frames.py        # GET /api/products/{id}/frames
    exports.py       # POST/GET/DELETE /api/exports
    images.py        # GET /img/... serves image files
scripts/
  build_manifest.py  # lists the library's PNGs and frames with their real sizes, writes manifest.json
  render_turntable.py# Blender script that renders the 36 360° frames
  export_frames.py   # exports the 36 360° frames as PNGs with a 1920 px long edge
assets/              # asset image library (PNGs + manifest.json) — NOT committed, mounted by docker
  frames/            # exported 360° frames (FRAMES_DIR defaults to <ASSET_DIR>/frames)
tests/
```

## Data

- **No database.** At startup, `data.py` reads `assets/manifest.json` (3,000 PNGs (200×200) with their real `width` and `height`), then generates 10,000 assets with `random.Random(SEED)` and keeps them in a list. Pagination, filtering and search all run on that list.
- The manifest covers only the PNGs at the top level of `assets/`; `assets/frames/` is never part of it.
- **Must be deterministic**: the same `SEED` and the same manifest always produce the same data in the same order. Do not use the global `random`, `uuid4()` or `datetime.now()` when generating data.
- IDs are `ast_00000` … `ast_09999`. Default sort: `created_at` descending, ties broken by `id`.
- An asset's `width`/`height` **come from the manifest** entry of the PNG it points to. Never invent them.
- About 8–12 `project` values; status is one of `draft | review | approved | archived`.
- If `assets/` or `manifest.json` is missing, **fail at startup** with a clear message. Never run silently with broken images.

## Images

- **Asset images**: PNG, 200×200 (sizes always come from the manifest, never hardcoded). Candidates download the image library ZIP and extract it into `./assets`; `docker-compose.yml` mounts `./assets:/app/assets:ro`.
- Every asset gets its own URL, `/img/assets/{asset_id}.png`; the router maps `asset_id` to the source file via the manifest. Do not expose the source file names directly: if 10,000 items shared ~300 URLs, the browser would cache everything and virtual-scrolling performance would be judged unfairly.
- **360° frames**: 36 frames at 0°, 10°, …, 350°, one PNG each with a 1920 px long edge (a frames-only setting, separate from the asset PNGs). Every asset shows the same 36 frames (from `assets/frames/1/`), served per asset at `/img/frames/{asset_id}/{index}.png`, so each asset has its own frame URLs. The `width`/`height` returned come from the real frame files.
- Static images return `Cache-Control: public, max-age=31536000, immutable` plus an `ETag`. JSON responses under `/api/*` return `Cache-Control: no-store`.

## API contract

Every endpoint lives under `/api` and accepts `?delay=<ms>` (capped at `MAX_DELAY_MS`).

| Endpoint                                             | Notes                                                                                                                                                                                                   |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/assets?cursor=&limit=&project=&status=&q=` | Returns `{items, next_cursor, total}`. `limit` defaults to 50, max 200. `total` is the count **after filtering**. `q` is case-insensitive and matches `name`. `next_cursor` is `null` on the last page. |
| `GET /api/products/{id}/frames`                      | `{id}` is an asset id. Returns `{product_id, frames}`: 36 frames in angle order; each has `index`, `angle`, `url`, `width`, `height`. Unknown ID → 404.                                                 |
| `POST /api/exports`                                  | Body `{"asset_ids": [...]}`. Returns 202 + `{job_id}`. Empty array, unknown IDs, or more than 100 IDs → 422.                                                                                            |
| `GET /api/exports/{job_id}`                          | `{job_id, status, progress, asset_count, created_at, download_url, error}`.                                                                                                                             |
| `DELETE /api/exports/{job_id}`                       | A `queued`/`running` job becomes `cancelled`. A finished job → 409.                                                                                                                                     |
| `POST /api/jobs`                                     | Starts a simulated long-running job. Body is optional: `{"label": "..."}`, max 100 characters. Returns 202 + `{job_id}`. A label that is not valid → 422.                                              |
| `GET /api/jobs/{job_id}`                             | `{job_id, status, progress, created_at, error}`. `status` is `queued`, `running`, `done`, `failed` or `cancelled`. `progress` is an integer 0–100 and never decreases. Unknown ID → 404.                 |
| `POST /api/jobs/{job_id}/cancel`                     | A `queued`/`running` job becomes `cancelled`; returns the job in the same format as `GET`. A finished job → 409. Unknown ID → 404.                                                                      |
| `GET /api/jobs/{job_id}/events`                      | Server-Sent Events (`text/event-stream`). Each event is `status`; its `data` is the same JSON as `GET /api/jobs/{job_id}`. The stream closes after a finished status. Unknown ID → 404 in JSON.          |
| `GET /health`                                        | `{"status": "ok", "assets_loaded": N}`. No delay, no rate limit.                                                                                                                                        |

One asset:

```json
{
  "id": "ast_00042",
  "name": "Living room render 042",
  "project": "Sunrise Tower",
  "status": "approved",
  "created_at": "2026-03-14T08:21:00Z",
  "width": 400,
  "height": 267,
  "url": "/img/assets/ast_00042.png"
}
```

- **Cursors are opaque strings** (base64url of the offset plus a hash of the active filters). A malformed cursor → 422. Candidates must never need to compute pages themselves.
- **Errors** always use `{"error": {"code": "...", "message": "..."}}`. Status codes in use: 404, 409, 422, 429 (with `Retry-After`). Override FastAPI's/Pydantic's default handlers so this format holds everywhere.
- Changing the API contract means changing the test brief. Do not rename fields, change status codes or change the error format without sign-off.

## Export jobs

- Fully simulated, stored in an in-memory `dict`, driven by `asyncio` tasks. Run **exactly 1 instance / 1 worker** (never uvicorn `--workers > 1`), otherwise jobs "disappear" between workers.
- Lifecycle: `queued` (1–2 s) → `running` (progress rises steadily, 20–40 s total) → `done` | `failed` | `cancelled`.
- `done`: `download_url` points to a fixed sample ZIP file.
- `failed`: decided at job creation from `EXPORT_FAIL_RATE`; a failing job stops somewhere around 30–70% progress rather than failing immediately, and carries a readable `error.message`.
- Retry = create a new job with `POST`. There is no separate retry endpoint.
- `progress` is an integer 0–100 and never decreases.
- Finished jobs are purged after `EXPORT_TTL_SECONDS` to avoid leaking memory.
- Time goes through an injectable clock/scale (`EXPORT_TIME_SCALE`) so tests run fast; tests must never really sleep for 40 seconds.

## Configuration (environment variables)

| Variable             | Default              | Meaning                                                                    |
| -------------------- | -------------------- | -------------------------------------------------------------------------- |
| `ASSET_DIR`          | `/app/assets`        | Mounted image library directory                                            |
| `FRAMES_DIR`         | `<ASSET_DIR>/frames` | 360° frames directory                                                      |
| `SEED`               | `42`                 | Data generation seed                                                       |
| `ASSET_COUNT`        | `10000`              | Number of assets                                                           |
| `EXPORT_FAIL_RATE`   | `0.2`                | Export failure rate; overridable with `?fail_rate=` on `POST /api/exports` |
| `EXPORT_TIME_SCALE`  | `1.0`                | Job duration multiplier (tests use a small value)                          |
| `EXPORT_TTL_SECONDS` | `600`                | How long finished jobs are kept                                            |
| `MAX_DELAY_MS`       | `10000`              | Cap for `?delay=`                                                          |
| `RATE_LIMIT`         | `120/minute`         | Per-IP limit, applied to `/api/*` only                                     |
| `PUBLIC_BASE_URL`    | (empty)              | If set, returned image URLs are absolute                                   |

## Infrastructure

- **CORS**: `allow_origins=["*"]`, no credentials, `expose_headers=["Retry-After"]`. Candidates deploy their frontends to Vercel/Netlify.
- **Rate limiting** (small in-memory middleware in `app/middleware.py`, per IP, sliding window) applies to `/api/*` only. Never apply it to `/img/*`: the thumbnail grid loads hundreds of images per scroll.
- **Delay** is a FastAPI dependency (`apply_delay` in `app/deps.py`) on every `/api` router (`dependencies=API_DEPENDENCIES` in `main.py`), using `await asyncio.sleep`, never `time.sleep`.
- Public HTTPS deployment goes on a host **without cold starts** (Fly.io, Railway, or a VPS + Caddy). The deployment uses the same image library as the Docker setup.

## Testing

These must stay green before committing:

- Deterministic data: generating twice with the same seed gives identical results.
- Walking all 10,000 items via `next_cursor`: no duplicates, no gaps; with filters, `total` matches the number of items walked.
- Combined `project` + `status` + `q` filters behave correctly.
- Frames: exactly 36, in angle order.
- Exports: full lifecycle with `EXPORT_FAIL_RATE=0` and `=1`, cancel while running, 409 when cancelling a finished job, 422 on bad input.
- Shared error format for 404/409/422/429.
- CORS headers present; `/img/*` sends the correct `Cache-Control`.

## Code conventions

- Python 3.12 managed by uv, full type hints, Pydantic v2, `ruff` for lint/format (a dev dependency, run via `uv run`).
- Every endpoint has a `summary`, a `description` and a response example, so `/docs` works as documentation for candidates.
- No heavy dependencies (ORM, Redis, Celery…): the mock must run with a single `docker compose up`.
- Never commit `assets/`, the image library ZIP or large renders; commit only the scripts that produce them.

<!-- gortex:communities:start -->
## Codebase Overview (generated by Gortex)

- **Languages:** python (primary), contract, dockerfile, gitattributes, gitignore, go, markdown, py, toml, yaml
- **Most-referenced symbols:** `get` (10 usages), `Settings` (7 usages), `pydantic.Field` (5 usages), `error_response` (4 usages), `Path` (3 usages), `fastapi.testclient.TestClient` (2 usages), `HealthResponse` (2 usages), `create_app` (2 usages), `join` (2 usages), `HTTPStatus` (1 usages)
- **Graph size:** 210 nodes, 379 edges
- **Breakdown:** 5 builtins, 4 config_keys, 2 contracts, 9 docs, 15 files, 31 functions, 2 images, 28 imports, 4 methods, 31 modules, 28 params, 15 types, 36 variables

## MANDATORY: Use Gortex MCP tools instead of Read/Grep/Glob

Gortex is running as an MCP server. You **MUST** prefer graph queries over file reads on every task in this repo — `search_symbols`, `find_usages`, `get_symbol_source`, `get_editing_context`, `smart_context`, `edit_symbol` / `edit_file` / `rename_symbol` / `batch_edit`. Hook posture is configurable; follow every Gortex hook instruction even when `Read` / `Grep` / `Glob` remain callable. The full per-tool catalog loads via `tools/list` — not restated here.

### Calibration: the graph narrows scope, source confirms behavior

The mandate above stands — but graph queries *narrow scope*, they do not *replace reading the implementation*. The graph tells you **where** the logic lives and **what** connects to it; the source tells you **how** it behaves. For the symbol you are about to change or depend on, read its full body with `get_symbol_source` — do not act on a one-line summary alone.

Be especially deliberate with **behavior-critical code** — database migrations, retry / fallback / error-recovery paths, compatibility shims, concurrency-sensitive sections, and the tests that pin them. For these, call `get_symbol_source` and read the real implementation; never pass `compress_bodies:true`, which elides exactly the branches that carry the risk. Reserve compressed bodies and graph summaries for breadth (surveying many symbols); use full source for the few you are about to commit to.

## Required workflow (every task on this repo)

These are not suggestions — run each step at the trigger.

1. Confirm the daemon is up with `index_health` (cheap liveness + scope). Call `graph_stats` only when you actually need node/edge counts or `per_repo` orientation — it returns a large payload and can block during warmup.
2. If `total_nodes` is 0, **call** `index_repository` with `"."` before anything else.
3. In multi-repo mode, **call** `get_active_project` to check scope; use `set_active_project` to switch.
4. Open a non-trivial task with `smart_context` for orientation. For a single known symbol or file, go straight to `search_symbols` / `get_symbol_source` — don't front-load `smart_context` before every read.
5. Before editing a file, **call** `get_editing_context` on it first.
6. Before changing any function signature, **call** `verify_change` to catch broken callers and interface implementors (cross-repo).
7. For any refactor, **call** `get_edit_plan` then `batch_edit` to apply atomically.
8. Verify with the project's real build/test. Reserve `check_guards` for guard-relevant changes and `get_test_targets` to find the tests covering a substantive change — not mechanically after every edit.

<!-- gortex:communities:end -->
