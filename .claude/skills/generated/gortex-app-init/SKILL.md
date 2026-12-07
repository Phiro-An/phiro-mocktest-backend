---
name: gortex-app-init
description: "Work in the app · __init__ area — 6 symbols across 1 files (95% cohesion)"
---

# app · __init__

6 symbols | 1 files | 95% cohesion

## When to Use

Use this skill when working on files in:
- `app/errors.py`

## Key Files

| File | Symbols |
|------|---------|
| `app/errors.py` | __init__, status_code, headers, message, ApiError, ... |

## Entry Points

- `app/errors.py::ApiError.__init__`

## How to Explore

```
analyze(operation:"communities", id:"community-0")
explore(operation:"context", task:"understand app · __init__", format:"gcx")
relations(operation:"usages", target:{symbol:"app/errors.py::ApiError.__init__"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
