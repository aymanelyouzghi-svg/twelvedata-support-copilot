# Streaming prices with WebSocket

tags: websocket, ws, streaming, real-time stream, live prices, connection closed, disconnect, subscribe, trial symbols

Connect to `wss://ws.twelvedata.com` and authenticate with your key as an `apikey` query parameter or an `X-TD-APIKEY` header.

**Plan access**

- Full WebSocket access is on **Pro** (individual) and **Venture** (business) plans and above, for any instrument.
- **Basic and Grow** can only test: one connection and up to 8 symbols at once, from the trial symbol list.

**Limits**

- Up to **3 connections** per key (for example production, staging, local). Opening a **4th connection closes the oldest one** — a common cause of "my stream keeps disconnecting" tickets, for example when teammates run the app with the same key.
- No limit on the number of subscribed symbols on full-access plans.
- A single message from the client can't exceed 1 MB.

You can try streaming in the WebSocket Playground in the dashboard.
