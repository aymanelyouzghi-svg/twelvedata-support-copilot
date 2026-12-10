# Latest data: /quote and /price

tags: quote, price, latest price, real-time, is_market_open, change, percent_change, 52 week, fifty_two_week, close, previous_close

- `GET /price` returns just the latest price.
- `GET /quote` returns a fuller snapshot: `open`, `high`, `low`, `close`, `volume`, `previous_close`, `change`, `percent_change`, `is_market_open`, and a `fifty_two_week` block (52-week low, high and range). For crypto it also includes rolling changes such as `rolling_1d_change`.

Both cost 1 credit per symbol.

## Common questions

- **"The price looks old."** Check `is_market_open`. When the market is closed, the quote shows the last session's values.
- **"Wrong instrument returned."** The same ticker can trade on several exchanges. Add `exchange` or `mic_code` to the request.
- **"I need pre/post-market prices."** Add `prepost=true` (Pro/Venture plans and above); the response then includes `extended_price` and related fields.
