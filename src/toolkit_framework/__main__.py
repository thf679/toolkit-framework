"""Allow ``python -m toolkit_framework ...`` to invoke the CLI."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
