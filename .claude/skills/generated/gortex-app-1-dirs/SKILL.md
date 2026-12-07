---
name: gortex-app-1-dirs
description: "Work in the app +1 dirs area — 5 symbols across 3 files (73% cohesion)"
---

# app +1 dirs

5 symbols | 3 files | 73% cohesion

## When to Use

Use this skill when working on files in:
- `app/errors.py`
- `app/main.py`
- `external-call::dep:fastapi.FastAPI`

## Key Files

| File | Symbols |
|------|---------|
| `app/errors.py` | register_error_handlers, app |
| `app/main.py` | app_settings, create_app |
| `external-call::dep:fastapi.FastAPI` | fastapi.FastAPI |

## Entry Points

- `app/errors.py::register_error_handlers`
- `app/main.py::create_app`

## Connected Communities

- **. +1 dirs · get** (1 cross-edges)

## How to Explore

```
analyze(operation:"communities", id:"community-6")
explore(operation:"context", task:"understand app +1 dirs", format:"gcx")
relations(operation:"usages", target:{symbol:"app/errors.py::register_error_handlers"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
