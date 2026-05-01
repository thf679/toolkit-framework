# {{name}}

{{description}}

A composite project built on
[toolkit-framework](https://github.com/thf679/toolkit-framework). The
[`tools.lock`](./tools.lock) file declares which tool repositories to pull in
and pins their versions.

## Bootstrap

```bash
pip install toolkit-framework
toolkit validate
toolkit resolve            # prints the topological load order
```

## Add a tool

1. Append an entry to `tools.lock`:

   ```yaml
   registry:
     - name: linter
       source: github.com/your-org/tool-linter
       version: v1.0.0
       path: tools/linter
   ```

2. Bring the tool source into the working tree (either via Git submodule or a
   bootstrap script that clones into `tools/<name>` at the pinned version).

3. Re-run `toolkit validate`. The framework checks the manifest, version
   constraints, and dependency graph.

## Layout

```
{{name}}/
├── tools.lock                  # Pinned tool registry
├── tools/                      # Tool sources land here
├── config/                     # Per-tool configuration
└── .github/workflows/ci.yml    # Validates manifests + load order on every push
```
