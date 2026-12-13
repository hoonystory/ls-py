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
- `src/ls_py/storage/`: MongoDB persistence adapters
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
one second apart, to respect the API rate limit. Completed news items are
upserted into MongoDB using `realkey` as the document ID. Set `MONGODB_URI`,
`MONGODB_DATABASE`, and `MONGODB_COLLECTION` in `.env` to configure the
connection. By default, it uses the local MongoDB server at
`mongodb://localhost:27017`, database `realtime`, collection `nws`. Stop it with
`Ctrl+C`.

MongoDB documents store the real-time news body fields at the top level, use
`_id` as the unique `realkey`, and store the joined `t3102OutBlock1.sBody`
chunks in `content`. The garbled `t3102OutBlock2.sTitle` is not used; the title
from the real-time news message is retained instead.

The WebSocket subscription reconnects after network errors or server-initiated
disconnects, including the daily server reset. Retries use exponential backoff
from 1 second up to 60 seconds, and each connection sends a fresh subscription.
