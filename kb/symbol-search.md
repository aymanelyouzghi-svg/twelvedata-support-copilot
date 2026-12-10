# Finding the right symbol with /symbol_search

tags: symbol, ticker, symbol_search, search, exchange, mic_code, not found, 404, wrong symbol, isin, which plan, access, show_plan

`GET /symbol_search?symbol=...` returns matching instruments, most relevant first. It costs 1 credit per request.

Each result includes `symbol`, `instrument_name`, `exchange`, `mic_code`, `exchange_timezone`, `instrument_type`, `country` and `currency`.

- `outputsize` sets how many matches come back (default 30, max 120).
- `show_plan=true` adds an `access` field showing which plan level is needed for that instrument — useful when a customer gets a 403.

Use it when a customer reports a 404, or when a ticker returns data for the wrong company or exchange.
