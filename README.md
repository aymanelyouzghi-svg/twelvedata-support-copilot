# Twelve Data Support Copilot

A small toolkit for a customer success and support team at an API company, built around [Twelve Data](https://twelvedata.com)'s public documentation:

1. **AI support assistant** – reads a customer ticket, finds the right help article, runs live checks on the API, and drafts a reply with internal notes and an escalation flag.
2. **Answer-quality evaluation** – a fixed set of real-style tickets that scores the assistant, so changes to the knowledge base or prompt can be measured instead of guessed.
3. **Customer health monitor** – scores every account, flags churn risk and expansion opportunities, and posts alerts to Slack or Discord through a webhook.

> Unofficial demo project by Ayman El Youzghi, built with AI-assisted coding (Claude Code). Not affiliated with Twelve Data. The API facts in `kb/` come from Twelve Data's public docs (December 2026). The customer data in `health/sample_usage.csv` is fictional.

---

## Quick start

Requires Python 3.10+. No dependencies are needed for offline mode.

```bash
# 1. Draft a reply (offline: no keys needed)
python ask.py "I keep getting 429 errors when my dashboard polls 20 symbols every 10 seconds"

# 2. Same, with sample API responses to show the diagnostic checks
python ask.py --mock "Getting 429 errors for AAPL and BTC/USD"

# 3. Measure answer quality
python eval/run_eval.py

# 4. Customer health report (dry run)
python health/monitor.py

# 5. Tests
python -m unittest discover tests
```

### Optional: live mode

```bash
pip install -r requirements.txt
export TWELVE_DATA_API_KEY=...      # free key from twelvedata.com; live checks cost 1 credit each
export ANTHROPIC_API_KEY=...        # replies are written by Claude instead of the offline template

python ask.py --live "Getting a 404 for TSLAX"
python eval/run_eval.py --llm
python health/monitor.py --webhook https://hooks.slack.com/services/...   # or --format discord
```

---

## Example

```
$ python ask.py --mock "Hi, I keep getting 429 errors since this morning when my dashboard polls 20 symbols like AAPL and BTC/USD every 10 seconds."

DRAFT REPLY  (engine: offline template)
Here's what I found:
- Usage: 8/8 requests this minute (plan: basic). Daily: 742/800 credits (resets midnight UTC).
- Key is at its per-minute limit right now — consistent with 429 errors.
- Key has used 90%+ of its daily Basic-plan credits.
...
--- internal notes ---
KB sources : credits-and-limits, time-series
escalate   : no
```

```
$ python health/monitor.py
AT RISK     45    499  Blue Harbor Capital (Venture)
                      - API usage down 69% week over week
                      - no dashboard login for 19 days
AT RISK     30     79  Delta FX Signals (Grow)
                      - API usage stopped completely this week
...
2 at-risk accounts, $578 MRR at risk

Expansion opportunities:
  + Atlas Trading Bots (Pro): growing usage and 640 rate-limit hits/week — outgrowing the Pro plan; propose an upgrade call
```

---

## How it works

| Part | What it does | Design choice |
|------|--------------|---------------|
| `kb/` | 9 short help articles (auth, credits, errors, time series, quote, symbol search, batch, WebSocket, usage) | Written in customer language; a `tags:` line holds the words customers actually use |
| `copilot/kb.py` | Ranks articles for a ticket (TF-IDF + tag boost + light stemming) | No external search service, so it runs anywhere and is easy to debug |
| `copilot/diagnostics.py` | Spots error codes, symbols and invalid `interval` values; with a key, checks `/api_usage` and `/symbol_search` | Only 1-credit endpoints; the key goes in the `Authorization` header, never the URL |
| `copilot/assistant.py` | Drafts the reply with Claude, using **only** the retrieved articles and findings | The prompt forbids inventing limits or plans and says "check with the team" when unsure; an offline template keeps it working without an LLM |
| `eval/` | 12 tickets with the article and facts a correct answer must contain | Retrieval accuracy + fact coverage give a number to track before and after each change |
| `health/monitor.py` | Health score per account, churn and expansion flags, webhook alerts | Rules a CSM can read and tune, sorted by revenue at risk |

### Current scores (offline template)

```
Retrieval accuracy : 12/12 (100%)
Fact coverage      : 14/15 (93%)
```

The one miss (a 429 reply that doesn't mention "per minute") shows what the eval is for: it catches gaps that are easy to miss by reading a few replies.

---

## What I'd do next with real data

- Feed the assistant from the real help center and past solved tickets, and track the eval score weekly.
- Log every draft an agent edits heavily as a new eval case. These are the cases the assistant gets wrong.
- Replace the CSV with a daily export from the usage database, and tune the health thresholds against accounts that actually churned.
- Send at-risk alerts straight into the CRM as tasks with an owner, not just as chat messages.
