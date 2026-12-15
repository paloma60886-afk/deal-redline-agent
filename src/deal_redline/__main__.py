"""Module entrypoint supporting `python -X utf8 -m deal_redline ...`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
