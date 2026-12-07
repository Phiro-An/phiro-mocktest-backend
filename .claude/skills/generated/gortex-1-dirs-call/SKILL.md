---
name: gortex-1-dirs-call
description: "Work in the . +1 dirs · __call__ area — 13 symbols across 3 files (95% cohesion)"
---

# . +1 dirs · __call__

13 symbols | 3 files | 95% cohesion

## When to Use

Use this skill when working on files in:
- ``
- `app/middleware.py`
- `external-call::dep:starlette.datastructures.MutableHeaders`

## Key Files

| File | Symbols |
|------|---------|
| `` | startswith |
| `app/middleware.py` | scope, receive, __call__, message, send, ... |
| `external-call::dep:starlette.datastructures.MutableHeaders` | starlette.datastructures.MutableHeaders |

## Entry Points

- `app/middleware.py::ApiNoStoreMiddleware.__call__`
- `app/middleware.py::send_with_no_store`

## How to Explore

```
analyze(operation:"communities", id:"community-4")
explore(operation:"context", task:"understand . +1 dirs · __call__", format:"gcx")
relations(operation:"usages", target:{symbol:"app/middleware.py::ApiNoStoreMiddleware.__call__"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
