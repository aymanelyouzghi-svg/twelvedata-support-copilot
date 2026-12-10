# Error codes

tags: error, status error, 400, 401, 403, 404, 414, 429, 500, bad request, forbidden, not found, internal server error, parameter too long

When a request fails, the API returns JSON with three fields: `code`, `message` and `status` (which is `"error"`). The `message` usually names the parameter that caused the problem, so always ask the customer for it.

| Code | Meaning | First thing to check |
|------|---------|----------------------|
| 400 | Bad request — a parameter is wrong or invalid | Read the `message`; often a wrong `interval` value or date format |
| 401 | Unauthorized — API key invalid or wrong | See the authentication article |
| 403 | Forbidden — the key's plan doesn't include this data | Data or endpoint needs a higher plan; check plan access with `symbol_search` and `show_plan=true` |
| 404 | Not found — the requested data doesn't exist | Symbol, exchange or date range may be wrong; check with `/symbol_search` |
| 414 | Parameter too long — the list of values is longer than allowed | Split the request into smaller batches |
| 429 | Too many requests — limit reached | See the credits and rate limits article |
| 500 | Server-side problem | Retry later; if it persists, escalate to engineering with the request and timestamp |
