---
name: gortex-1-dirs-get
description: "Work in the . +1 dirs · get area — 13 symbols across 4 files (85% cohesion)"
---

# . +1 dirs · get

13 symbols | 4 files | 85% cohesion

## When to Use

Use this skill when working on files in:
- ``
- `external-call::dep:fastapi.testclient.TestClient`
- `tests/conftest.py`
- `tests/test_skeleton.py`

## Key Files

| File | Symbols |
|------|---------|
| `` | lower, get |
| `external-call::dep:fastapi.testclient.TestClient` | fastapi.testclient.TestClient |
| `tests/conftest.py` | app, client |
| `tests/test_skeleton.py` | test_validation_error_uses_error_format, client, test_cors_headers, app, test_health, ... |

## Entry Points

- `tests/test_skeleton.py::test_validation_error_uses_error_format`
- `tests/test_skeleton.py::test_health`
- `tests/test_skeleton.py::test_cors_headers`
- `tests/test_skeleton.py::test_unknown_api_route_uses_error_format_and_no_store`
- `tests/conftest.py::client`

## How to Explore

```
analyze(operation:"communities", id:"community-18")
explore(operation:"context", task:"understand . +1 dirs · get", format:"gcx")
relations(operation:"usages", target:{symbol:"tests/test_skeleton.py::test_validation_error_uses_error_format"}, format:"gcx")
```

_`format: "gcx"` returns the [GCX1 compact wire format](../../docs/wire-format.md) — round-trippable, ~27% fewer tokens than JSON. Drop it for JSON output; agents using `@gortex/wire` or the Go `github.com/gortexhq/gcx-go` package decode either._
