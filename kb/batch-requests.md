# Batch requests

tags: batch, multiple requests, bulk, post, many symbols, concurrent, partial data

Send several API calls in one go with `POST https://api.twelvedata.com/batch` and a JSON body. Each key is your own request ID and each value holds the endpoint URL to call, for example:

```json
{
  "req_1": {"url": "/quote?symbol=AAPL"},
  "req_2": {"url": "/time_series?symbol=EUR/USD&interval=1h&outputsize=10"}
}
```

Things customers often miss:

- **Credits are not saved.** A batch uses the sum of the credits of the requests inside it.
- **Partial results are possible.** If the batch needs more credits than are left, only part of the data is returned.
- **Errors are per request.** One failing request does not stop the others; check each entry's own `status`.
- The number of concurrent requests depends on the plan.
