# Checking usage with /api_usage

tags: api_usage, usage, current usage, plan limit, daily usage, how many credits, remaining, plan category

`GET https://api.twelvedata.com/api_usage` shows how much of the plan a key is using. It costs 1 credit.

Response fields:

- `current_usage` — requests made in the last minute
- `plan_limit` — the per-minute limit for the plan
- `daily_usage` — credits used today since midnight UTC (Basic plan only)
- `plan_daily_limit` — the daily cap, 800 (Basic plan only)
- `plan_category` — the plan name, e.g. `basic`
- `timestamp` — current time in UTC

This is the first thing to check for any 429 or "I'm running out of credits" ticket.
