---
name: gortex-tests-2-dirs
description: "Work in the tests +2 dirs area — 7 symbols across 4 files (84% cohesion)"
---

# tests +2 dirs

7 symbols | 4 files | 84% cohesion

## When to Use

Use this skill when working on files in:
- ``
- `app/config.py`
- `tests/conftest.py`
- `tests/test_skeleton.py`

## Key Files

| File | Symbols |
|------|---------|
| `` | Path, pathlib.Path |
| `app/config.py` | _default_frames_dir, Settings |
| `tests/conftest.py` | tmp_path, app |
| `tests/test_skeleton.py` | test_frames_dir_defaults_under_asset_dir |

## Entry Points

- `tests/test_skeleton.py::test_frames_dir_defaults_under_asset_dir`
- `tests/conftest.py::app`

## Connected Communities

- **app +1 dirs** (1 cross-edges)

## How to Explore

```
analyze(operation:"communities", id:"community-17")
explore(operation:"context", task:"understand tests +2 dirs", format:"gcx")
relations(operation:"usages", target:{symbol:"tests/test_skeleton.py::test_frames_dir_defaults_under_asset_dir"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
