"""
Entry point for ``python -m degiro_renta``, which runs the CLI and
exits with its exit code.
"""

# Own modules
from degiro_renta.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
