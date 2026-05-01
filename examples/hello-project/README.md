# hello-project — toolkit-framework example

A composite project that demonstrates two cooperating tools:

- **`greeter`** — provides the `greet` contract. Given a name, it returns a
  greeting.
- **`wrapper`** — depends on `greeter` and provides the `wrap` contract. It
  uses `greeter` to compose a wrapped greeting.

The dependency declaration in `wrapper/tool.yaml` ensures the framework loads
`greeter` first.

## Run

From the repository root (with the framework installed via
`pip install -e .`):

```bash
toolkit validate examples/hello-project/tools.lock
toolkit resolve  examples/hello-project/tools.lock
```

You should see:

```
  OK: greeter v1.0.0
  OK: wrapper v0.2.0

All 2 tools valid.
Load order: greeter -> wrapper
```

## Programmatic use

```python
from toolkit_framework import Framework

fw = Framework("examples/hello-project/tools.lock")
ctx = fw.load()
print(ctx.get_tool("wrapper").wrap("world"))   # → "[[Hello, world!]]"
```
