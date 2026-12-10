# Historical data with /time_series

tags: time_series, historical, history, candles, ohlc, interval, outputsize, start_date, end_date, timezone, 1min, 1day, intraday, invalid interval

`GET https://api.twelvedata.com/time_series` returns OHLCV candles (`datetime`, `open`, `high`, `low`, `close`, `volume`). It costs 1 credit per symbol.

**Required:** `interval` plus an instrument (usually `symbol`).

**Valid intervals:** `1min`, `5min`, `15min`, `30min`, `45min`, `1h`, `2h`, `4h`, `8h`, `1day`, `1week`, `1month`. Anything else (for example `1m`, `60min` or `daily`) returns a 400 error.

**How many candles:** `outputsize` can be 1 to 5000. With no dates set, the default is 30. With `start_date`/`end_date` set, the API returns up to the maximum for that range.

**Dates:** `start_date` and `end_date` use `2006-01-02` or `2006-01-02T15:04:05`. For forex and crypto these are read as UTC; for stocks, in the exchange's local time.

**Timezone:** `timezone` defaults to the exchange's timezone. It can be `UTC` or an IANA name like `America/New_York`, and only applies to intraday intervals (it is ignored for `1day`, `1week`, `1month`).

**Symbols:** stocks like `AAPL`, forex like `EUR/USD`, crypto pairs like `ETH/BTC`. If a ticker exists on several exchanges, add `exchange` (e.g. `NASDAQ`) or `mic_code` (e.g. `XNAS`).

**Extended hours:** `prepost=true` adds pre- and post-market candles for US equities on 1min–30min intervals, on Pro/Venture plans and above.
