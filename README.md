# toolkit-framework

A workflow framework that orchestrates independently versioned tool repositories
into composite projects. Each tool lives in its own repository with its own
release cycle; the framework wires them together via a manifest, a lock file,
and a runtime contract.

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for the full design.

## What you get

- **`toolkit init-tool <name>`** — scaffold a new tool repository from a
  template (`tool.yaml`, `src/`, `tests/`, reusable CI workflow).
- **`toolkit init-project <name>`** — scaffold a composite project that pulls
  in multiple tools via a `tools.lock`.
- **Dependency resolution** — topological-sort load order with cycle and
  missing-dependency detection.
- **Reusable CI workflow** — `.github/workflows/reusable-tool-ci.yml` that any
  tool repo can invoke via `workflow_call`.

## Install

```bash
pip install -e .
```

This exposes the `toolkit` CLI on your `$PATH`.

## Quickstart

### Create a new tool repository

```bash
toolkit init-tool linter --description "Static analysis for project sources"
cd tool-linter
git init && git add . && git commit -m "Initial scaffold"
```

The scaffold contains:

```
tool-linter/
├── README.md
├── tool.yaml                 # Manifest (name, version, contracts, deps)
├── pyproject.toml
├── src/
│   ├── __init__.py           # Exports the LinterTool class
│   └── cli.py                # Standalone CLI entry
├── tests/
│   └── test_tool.py
└── .github/workflows/
    └── ci.yml                # Calls the reusable framework workflow
```

### Create a composite project

```bash
toolkit init-project my-platform
cd my-platform
# edit tools.lock to pin the tools you want
toolkit validate
toolkit resolve            # prints load order
```

### Validate dependencies

```bash
toolkit validate ./tools.lock
toolkit resolve  ./tools.lock
```

`validate` checks every manifest is schema-valid and every required dependency
is present at a compatible version. `resolve` prints the topological load order.

## Reusable CI workflow

Tool repositories can depend on the framework's CI by adding this to their
`.github/workflows/ci.yml`:

```yaml
name: CI
on: [push, pull_request]
jobs:
  call-shared-ci:
    uses: thf679/toolkit-framework/.github/workflows/reusable-tool-ci.yml@main
    with:
      python-version: "3.11"
```

The reusable workflow validates `tool.yaml`, runs tests, and lints the
codebase. See [`templates/tool/.github/workflows/ci.yml`](templates/tool/.github/workflows/ci.yml)
for the canonical caller.

## Repository layout

```
toolkit-framework/
├── ARCHITECTURE.md                    # Full design document
├── README.md                          # This file
├── pyproject.toml
├── src/toolkit_framework/             # CLI + core orchestration
│   ├── base.py                        # BaseTool ABC, ToolContext
│   ├── manifest.py                    # tool.yaml / tools.lock parsers
│   ├── resolver.py                    # Topological-sort dep resolution
│   ├── bootstrap.py                   # Framework class
│   └── cli.py                         # `toolkit` entry point
├── templates/
│   ├── tool/                          # Source for `init-tool`
│   └── project/                       # Source for `init-project`
├── examples/
│   └── hello-project/                 # Demo composite project
├── tests/
└── .github/workflows/
    ├── ci.yml                         # Framework's own CI
    └── reusable-tool-ci.yml           # `workflow_call` for tool repos
```

## Status

Alpha. The contracts in `ARCHITECTURE.md` are stable; the `toolkit` CLI is
under active development and may change before `v1.0.0`.

## License

MIT — see [`LICENSE`](./LICENSE).
