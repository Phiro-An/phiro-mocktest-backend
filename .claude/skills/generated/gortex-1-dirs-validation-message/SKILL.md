---
name: gortex-1-dirs-validation-message
description: "Work in the . +1 dirs · _validation_message area — 6 symbols across 2 files (78% cohesion)"
---

# . +1 dirs · _validation_message

6 symbols | 2 files | 78% cohesion

## When to Use

Use this skill when working on files in:
- ``
- `app/errors.py`

## Key Files

| File | Symbols |
|------|---------|
| `` | append, join |
| `app/errors.py` | exc, _validation_message, _validation_error, exc |

## Entry Points

- `app/errors.py::_validation_message`
- `app/errors.py::_validation_error`

## Connected Communities

- **. +1 dirs · get** (2 cross-edges)
- **. +1 dirs · error_response** (1 cross-edges)

## How to Explore

```
analyze(operation:"communities", id:"community-3")
explore(operation:"context", task:"understand . +1 dirs · _validation_message", format:"gcx")
relations(operation:"usages", target:{symbol:"app/errors.py::_validation_message"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
