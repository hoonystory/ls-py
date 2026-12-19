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

OAuth access tokens are not printed by the client. To store one in the macOS
Keychain, inject a `KeychainTokenStore` when creating the login client:

```python
from ls_py.auth import Credentials, KeychainTokenStore, LoginClient

token_store = KeychainTokenStore()
token = LoginClient(
    Credentials.from_env(),
    token_store=token_store,
).login()
```

Retrieve the token later with `token_store.get_access_token()` or remove it
with `token_store.delete_access_token()`. Tokens are stored with their
expiration time when supplied by OAuth and are deleted when found expired.
Do not print or log the returned token. Python's standard `logging` module is
used for operational errors; applications can configure its handlers and
levels at their entry point.

### Package layout

- `src/ls_py/auth/`: credentials and OAuth token acquisition
- `src/ls_py/realtime/`: real-time services and shared WebSocket reconnect handling
- `src/ls_py/news/`: news details and persistence workflow
- `src/ls_py/websocket/`: explicit WebSocket session management utilities
- `src/ls_py/investor/`, `currency/`, `indices/`: service-specific commands
- `src/ls_py/storage/mongodb.py`: shared MongoDB connection management
- `src/ls_py/storage/news.py` and `futureoption.py`: domain-specific persistence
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

### KRX night futures and options master

Fetch one product group:

```shell
python3 -m ls_py.futureoption.market_data NFU
# Equivalent service-specific entry point:
python3 -m ls_py.futureoption.market_data.night_master NFU
```

Supported night-master groups are `NFU`, `NMF`, `NQF`, `NCF`, `NOP`, `NMO`,
`NQO`, and `NWO`. Running `python3 -m ls_py.futureoption.market_data` fetches
all groups sequentially, respecting the two-requests-per-second limit. Each
successful request prints its `t8455OutBlock` rows as a pandas table and stores
new instruments in MongoDB at database `future-option`, collection `master`. The
instrument `shcode` is used as MongoDB `_id`; previously stored instruments are
skipped without updating their existing documents. MongoDB uses `MONGODB_URI`
or defaults to `mongodb://localhost:27017`.

The shared market-data client also supports the index-futures master (`t8467`):

```shell
python3 -m ls_py.futureoption.market_data --service index-futures
python3 -m ls_py.futureoption.market_data --service index-futures V
# Equivalent service-specific entry point:
python3 -m ls_py.futureoption.market_data.index_futures V
```

The index-futures `gubun` accepts `V`, `S`, `Q`, or an empty string (the default,
for KOSPI 200 futures). Successful calls print `t8467OutBlock` as a pandas
table. Both services share the same request client and rate limiter. Other futureoption
service groups, such as charts, orders, and real-time prices, can be added as
separate subpackages.

Fetch the option master (`t8433`), which sends `dummy: ""` instead of `gubun`:

```shell
python3 -m ls_py.futureoption.market_data --service option-master
# Equivalent service-specific entry point:
python3 -m ls_py.futureoption.market_data.option_master
```

The command prints the successful response's `t8433OutBlock` rows as a pandas
table.

Fetch the options board (`t2301`) for a monthly or weekly contract:

```shell
python3 -m ls_py.futureoption.market_data.option_board_cli \
  --yyyymm 202604 --gubun G
# Weekly contract:
python3 -m ls_py.futureoption.market_data.option_board_cli \
  --yyyymm W1 --gubun W
```

`gubun` is `M` for mini, `G` for regular, or `W` for weekly options. The
command prints the market summary and separate call/put quote tables. Omitting
both options sends empty `yyyymm` and `gubun` values, matching the API sample
request and allowing the API to choose its default board.

Fetch one page of historical daily or minute bars (`t8427`):

```shell
python3 -m ls_py.futureoption.market_data \
  --service historical-time \
  --fo-gbn F --yyyy 2023 --mm 05 --cp-gbn 2 --actprice 0 \
  --focode 101T6000 --dt-gbn D
# Equivalent service-specific entry point:
python3 -m ls_py.futureoption.market_data.historical_time \
  --fo-gbn F --yyyy 2023 --mm 05 --cp-gbn 2 --actprice 0 \
  --focode 101T6000 --dt-gbn D
```

Use `--fo-gbn O` for options, `--cp-gbn 2` for calls or `3` for puts,
`--dt-gbn M` for minute bars, and provide `--min-term 05` for a five-minute
interval. Daily bars use an empty `min_term` by default. The command returns
the `t8427OutBlock` cursor and `t8427OutBlock1` bars as a table. To request the
next page, pass the returned cursor values as `--date` and `--time`. The t8427
request interval is at least one second.

### All stock themes

Fetch the t8425 theme list and print only its `t8425OutBlock` rows:

```shell
python3 -m ls_py.stock.sector
```

Fetch special-theme rankings (t1533). The default `gubun` is `1` (top
percentage gainers); `chgdate` defaults to `0`:

```shell
python3 -m ls_py.stock.sector --special-themes
python3 -m ls_py.stock.sector --special-themes --gubun 3 --chgdate 0
```

Supported `gubun` values are `1` (top percentage gainers), `2` (top
percentage losers), `3` (top trading-volume increase), `4` (bottom
trading-volume increase), `5` (highest advancing-stock ratio), `6` (lowest
advancing-stock ratio), `7` (top gainers relative to the comparison date), and
`8` (top losers relative to the comparison date). Requests are paced to no
more than one per second. The command prints only the `t1533OutBlock1` rows.

Fetch the stock prices and summary for a theme using its four-digit theme code:

```shell
python3 -m ls_py.stock.sector --theme-stocks 0151
```

The command prints the `t1537OutBlock` theme summary and `t1537OutBlock1`
stock rows. Requests are paced to no more than one per second.

### Clear WebSocket sessions

Use this only when session cleanup is needed; it may disconnect active
WebSocket clients for the account:

```shell
python3 -m ls_py.websocket
```

The same operation is available to other code as
`ls_py.websocket.clear_websocket_session(access_token)`. It is intentionally
not called automatically during WebSocket reconnects.

### Time-based investor trading trends

Subscribe to BMT with a product code:

```shell
python3 -m ls_py.investor 001
```

The `tr_key` is optional; omit it to send an empty value. Supported codes are
`001` (KOSPI), `101` (KP200), `301` (KOSDAQ), `550` (ELW), `560` (ETF), `600`
(stock futures), `700` (call options), `800` (put options), `900` (futures),
`940` (mini KP200 futures), `941`/`942` (mini KP200 call/put options), and
`946`/`947` (KP200 weekly call/put options). The subscriber prints incoming
messages and reconnects with backoff if the WebSocket is interrupted.

### Real-time USD spot information

Run the CUR WebSocket subscriber with its fixed `USD   ` subscription key:

```shell
python3 -m ls_py.currency
```

The subscriber prints incoming responses and reconnects with backoff if the
WebSocket is interrupted.

### Real-time US indices

Run the MK2 subscriber with one of the supported index keys:

```shell
python3 -m ls_py.indices DJI@DJI
```

Supported keys are `DJI@DJI` (Dow Jones Industrial Average), `NAS@IXIC`
(Nasdaq Composite), `SPI@SPX` (S&P 500), and `USI@SOXX` (Philadelphia
Semiconductor Index). Keys are sent as 16-character fields padded with trailing
spaces, matching the fixed-width WebSocket request format. The response body
fields are documented in `src/ls_py/realtime/indices.py`; messages are printed
as received and the subscriber reconnects with backoff. Real-time services
share the connection and exponential-backoff implementation in
`src/ls_py/realtime/client.py`.
