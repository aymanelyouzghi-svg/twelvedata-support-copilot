# Authentication and API keys

tags: api key, apikey, auth, authorization, header, 401, unauthorized, demo key, invalid key

All REST requests go to `https://api.twelvedata.com`.

There are two ways to send your key:

1. **Header (recommended):** `Authorization: apikey YOUR_API_KEY`
2. **Query parameter:** add `apikey=YOUR_API_KEY` to the URL, for example
   `https://api.twelvedata.com/quote?symbol=AAPL&apikey=YOUR_API_KEY`

The key `demo` works for trying out a few example requests, but a personal key is needed for full access. Premium endpoints and data need a higher plan.

## Troubleshooting a 401 (Unauthorized)

A 401 means the key is missing, mistyped or not valid. Check that:

- the key was copied without extra spaces or line breaks;
- the header is written exactly as `Authorization: apikey YOUR_API_KEY` (the word `apikey`, a space, then the key — not `Bearer`);
- you are not still sending the `demo` key from an example.

If the key is correct and the error continues, ask the customer for the full request URL (with the key removed) and the time of the error, and escalate.
