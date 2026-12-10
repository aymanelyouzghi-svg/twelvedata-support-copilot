"""Read a ticket, spot what it's about, and (optionally) run live checks on the customer's key."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ERROR_CODES = {400, 401, 403, 404, 414, 429, 500}
VALID_INTERVALS = ["1min", "5min", "15min", "30min", "45min", "1h", "2h", "4h", "8h",
                   "1day", "1week", "1month"]
# Common wrong interval spellings customers send, mapped to the valid value
INTERVAL_FIXES = {"1m": "1min", "5m": "5min", "15m": "15min", "30m": "30min", "60min": "1h",
                  "1hour": "1h", "1d": "1day", "daily": "1day", "1w": "1week", "weekly": "1week",
                  "1mo": "1month", "monthly": "1month"}
NOT_SYMBOLS = {"API", "URL", "JSON", "CSV", "HTTP", "REST", "UTC", "OK", "I", "ID", "AM", "PM",
               "FAQ", "SDK", "MIC", "ISIN", "FIGI", "ETF", "USD", "EUR", "GMT", "AI", "WS"}


@dataclass
class TicketSignals:
    error_codes: list[int] = field(default_factory=list)
    symbols: list[str] = field(default_factory=list)
    bad_intervals: dict[str, str] = field(default_factory=dict)
    mentions_websocket: bool = False


@dataclass
class DiagnosticReport:
    signals: TicketSignals
    findings: list[str] = field(default_factory=list)
    escalate: bool = False


def extract_signals(ticket: str) -> TicketSignals:
    s = TicketSignals()
    s.error_codes = sorted({int(c) for c in re.findall(r"\b(\d{3})\b", ticket) if int(c) in ERROR_CODES})
    pairs = re.findall(r"\b([A-Z]{2,5}/[A-Z]{2,5})\b", ticket)
    tickers = [t for t in re.findall(r"\b([A-Z]{2,5})\b", ticket) if t not in NOT_SYMBOLS]
    pair_parts = {p for pair in pairs for p in pair.split("/")}
    s.symbols = list(dict.fromkeys(pairs + [t for t in tickers if t not in pair_parts]))
    for m in re.findall(r"interval\s*[=:]\s*['\"]?([A-Za-z0-9]+)", ticket):
        if m not in VALID_INTERVALS:
            s.bad_intervals[m] = INTERVAL_FIXES.get(m.lower(), "")
    s.mentions_websocket = bool(re.search(r"websocket|\bws\b|stream", ticket, re.IGNORECASE))
    return s


def diagnose(ticket: str, client=None) -> DiagnosticReport:
    """Build findings from the ticket text, plus live checks when a client is given."""
    signals = extract_signals(ticket)
    report = DiagnosticReport(signals=signals)

    for bad, fix in signals.bad_intervals.items():
        hint = f" — use `{fix}` instead" if fix else ""
        report.findings.append(f"`interval={bad}` is not a valid interval{hint}. "
                               f"Valid values: {', '.join(VALID_INTERVALS)}.")
    if 500 in signals.error_codes:
        report.escalate = True
        report.findings.append("Customer reports a 500 (server-side). Ask for request + timestamp "
                               "and escalate to engineering if retries keep failing.")

    if client is None:
        return report

    # Live checks: each costs 1 credit on the customer's/test key
    usage_relevant = not signals.error_codes or bool(set(signals.error_codes) & {429, 403})
    if usage_relevant:
        try:
            u = client.api_usage()
            line = (f"Usage: {u.get('current_usage')}/{u.get('plan_limit')} requests this minute "
                    f"(plan: {u.get('plan_category')}).")
            if u.get("plan_daily_limit"):
                line += f" Daily: {u.get('daily_usage')}/{u.get('plan_daily_limit')} credits (resets midnight UTC)."
            report.findings.append(line)
            if u.get("current_usage", 0) >= u.get("plan_limit", 1):
                report.findings.append("Key is at its per-minute limit right now — consistent with 429 errors.")
            if u.get("plan_daily_limit") and u.get("daily_usage", 0) >= 0.9 * u["plan_daily_limit"]:
                report.findings.append("Key has used 90%+ of its daily Basic-plan credits.")
        except Exception as e:  # report, don't crash the support flow
            report.findings.append(f"Could not read /api_usage: {e}")

    for sym in signals.symbols[:3]:
        try:
            matches = client.symbol_search(sym, outputsize=3)
            if not matches:
                report.findings.append(f"`{sym}`: no match in /symbol_search — likely a wrong ticker (explains a 404).")
            else:
                m = matches[0]
                exch = m.get("exchange", "?")
                access = m.get("access", {})
                plan = access.get("plan") or access.get("global") if isinstance(access, dict) else None
                extra = f", plan needed: {plan}" if plan else ""
                report.findings.append(f"`{sym}` found: {m.get('instrument_name')} on {exch}{extra}.")
        except Exception as e:
            report.findings.append(f"Could not check `{sym}`: {e}")
    return report
