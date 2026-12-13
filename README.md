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

### Run the real-time news subscriber

Install the package in editable mode, then load your local credentials and run
the subscriber from the project root:

```shell
python3 -m pip install -e .
set -a
. ./.env
set +a
python3 -m ls_py.news
```

The subscriber prints incoming NWS messages and requests each full news item
using its `realkey`. Detail requests are queued and sent sequentially, at least
one second apart, to respect the API rate limit. Stop it with `Ctrl+C`.
