---
name: gortex-1-dirs-http-error
description: "Work in the . +1 dirs · _http_error area — 4 symbols across 2 files (70% cohesion)"
---

# . +1 dirs · _http_error

4 symbols | 2 files | 70% cohesion

## When to Use

Use this skill when working on files in:
- ``
- `app/errors.py`

## Key Files

| File | Symbols |
|------|---------|
| `` | HTTPStatus, http.HTTPStatus |
| `app/errors.py` | _http_error, exc |

## Entry Points

- `app/errors.py::_http_error`

## Connected Communities

- **. +1 dirs · error_response** (1 cross-edges)
- **. +1 dirs · get** (1 cross-edges)

## How to Explore

```
analyze(operation:"communities", id:"community-5")
explore(operation:"context", task:"understand . +1 dirs · _http_error", format:"gcx")
relations(operation:"usages", target:{symbol:"app/errors.py::_http_error"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
