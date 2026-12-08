# ls-py

Python package for the LS project. Features will be implemented here incrementally; this repository is independent of the legacy project.

## Development setup

Requires Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -m pytest
```

Application code lives under `src/ls_py/`, and automated tests live under `tests/`.
