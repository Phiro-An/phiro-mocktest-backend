---
name: gortex-1-dirs-error-response
description: "Work in the . +1 dirs · error_response area — 12 symbols across 2 files (86% cohesion)"
---

# . +1 dirs · error_response

12 symbols | 2 files | 86% cohesion

## When to Use

Use this skill when working on files in:
- `app/errors.py`
- `external-call::dep:fastapi.responses.JSONResponse`

## Key Files

| File | Symbols |
|------|---------|
| `app/errors.py` | ErrorBody, status_code, _unhandled, __, error_response, ... |
| `external-call::dep:fastapi.responses.JSONResponse` | fastapi.responses.JSONResponse |

## Entry Points

- `app/errors.py::_api_error`
- `app/errors.py::_unhandled`
- `app/errors.py::error_response`

## How to Explore

```
analyze(operation:"communities", id:"community-1")
explore(operation:"context", task:"understand . +1 dirs · error_response", format:"gcx")
relations(operation:"usages", target:{symbol:"app/errors.py::_api_error"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
