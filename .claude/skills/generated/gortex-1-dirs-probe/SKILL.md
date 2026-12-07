---
name: gortex-1-dirs-probe
description: "Work in the . +1 dirs · probe area — 3 symbols across 2 files (100% cohesion)"
---

# . +1 dirs · probe

3 symbols | 2 files | 100% cohesion

## When to Use

Use this skill when working on files in:
- `external-call::dep:fastapi.Query`
- `tests/test_skeleton.py`

## Key Files

| File | Symbols |
|------|---------|
| `external-call::dep:fastapi.Query` | fastapi.Query |
| `tests/test_skeleton.py` | probe, n |

## Entry Points

- `tests/test_skeleton.py::probe`

## How to Explore

```
analyze(operation:"communities", id:"community-16")
explore(operation:"context", task:"understand . +1 dirs · probe", format:"gcx")
relations(operation:"usages", target:{symbol:"tests/test_skeleton.py::probe"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
