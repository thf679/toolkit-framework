# tool-{{name}}

{{description}}

A [toolkit-framework](https://github.com/thf679/toolkit-framework) tool. It
plugs into composite projects by declaring its contracts and dependencies in
[`tool.yaml`](./tool.yaml).

## Develop

```bash
pip install -e ".[dev]"
pytest
```

## Standalone CLI

```bash
python -m src.cli --help
```

## Manifest

See [`tool.yaml`](./tool.yaml). Update the `contracts.provides` and
`runtime.dependencies` sections as the tool evolves.

## License

MIT — see [`LICENSE`](./LICENSE).
