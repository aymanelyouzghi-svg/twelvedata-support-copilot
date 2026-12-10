# API credits and rate limits

tags: credits, rate limit, limit, per minute, daily limit, 800, basic plan, free plan, quota, 429, too many requests, usage

Every request uses API credits. Most market data endpoints (`/quote`, `/time_series`, `/price`) cost **1 credit per symbol**, so a request for 5 symbols costs 5 credits.

- Credits are counted **per minute** on every plan.
- Only the **Basic** (free) plan also has a **daily cap of 800 credits**, which resets at **midnight UTC**.
- Paid plans have **no daily limit** — only the per-minute limit.

## Troubleshooting a 429 (Too Many Requests)

A 429 means the key has hit its limit. Typical causes:

- a loop or dashboard that polls many symbols every few seconds;
- requesting many symbols at once (each one costs a credit);
- on the Basic plan, using up the 800 daily credits (they come back at midnight UTC).

What to suggest:

1. Call `/api_usage` to see current usage against the plan limit.
2. Spread requests over the minute, or cache results instead of re-requesting.
3. For live prices on many symbols, consider WebSocket (Pro plan and above) instead of polling REST.
4. If the customer genuinely needs more volume, point them to a higher plan.
