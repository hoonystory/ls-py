# ls-py

Python package for the LS project. Features will be implemented here incrementally; this repository is independent of the legacy project.

## Development setup

Requires Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install -e ".[dev]"
python -m pytest
```

### Credentials

Copy `.env.example` to `.env` and replace the demo values with credentials issued for your LS OpenAPI account. The values in `.env.example` are intentionally fake and cannot authenticate. Never commit `.env` or real credentials.

### Package layout

- `src/ls_py/auth/`: credentials and OAuth token acquisition
- `src/ls_py/news/`: NWS WebSocket subscription and message stream
- `tests/`: offline unit tests (no live API connection)
