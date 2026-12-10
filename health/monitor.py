#!/usr/bin/env python3
"""Customer health monitor: score every account, flag churn risk, and alert the team.

Each account starts at 100 and loses points for warning signs a CSM would look for:
usage drop, high error rate, hitting rate limits, many tickets, not logging in.
At-risk accounts are posted to a Slack or Discord channel through an incoming webhook,
with the reasons and a suggested next action, sorted by revenue at risk.

  python health/monitor.py                       # print the report (dry run)
  python health/monitor.py --webhook URL         # also post alerts (Slack format)
  python health/monitor.py --webhook URL --format discord
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CSV = Path(__file__).with_name("sample_usage.csv")
AT_RISK_BELOW = 60
WATCH_BELOW = 80


@dataclass
class Health:
    customer_id: str
    company: str
    plan: str
    mrr: float
    score: int
    reasons: list[str] = field(default_factory=list)
    action: str = ""
    expansion: str = ""

    @property
    def status(self) -> str:
        if self.score < AT_RISK_BELOW:
            return "AT RISK"
        if self.score < WATCH_BELOW:
            return "WATCH"
        return "HEALTHY"


def score_account(row: dict) -> Health:
    calls_now = int(row["calls_last_7d"])
    calls_before = int(row["calls_prev_7d"])
    error_rate = float(row["error_rate_pct"])
    limit_hits = int(row["rate_limit_hits_7d"])
    tickets = int(row["tickets_30d"])
    idle_days = int(row["days_since_login"])

    score, reasons, actions = 100, [], []

    if calls_before > 0:
        change = (calls_now - calls_before) / calls_before
        if calls_now == 0:
            score -= 50
            reasons.append("API usage stopped completely this week")
            actions.append("call the customer this week — integration may be broken or replaced")
        elif change <= -0.5:
            score -= 35
            reasons.append(f"API usage down {abs(change):.0%} week over week")
            actions.append("reach out to understand the drop (project ended? moved to a competitor?)")
        elif change <= -0.2:
            score -= 15
            reasons.append(f"API usage down {abs(change):.0%} week over week")
    if error_rate >= 5:
        score -= 25
        reasons.append(f"{error_rate:.1f}% of requests failing")
        actions.append("pull their top error codes and send a fix guide (likely bad parameters or symbols)")
    elif error_rate >= 2:
        score -= 10
        reasons.append(f"{error_rate:.1f}% error rate")
    if limit_hits >= 100:
        score -= 15
        reasons.append(f"{limit_hits} rate-limit (429) hits in 7 days")
        actions.append("frustration risk AND upsell signal: suggest caching/WebSocket or a higher plan")
    if tickets >= 5:
        score -= 15
        reasons.append(f"{tickets} support tickets in 30 days")
        actions.append("review their ticket history and offer a short onboarding call")
    if idle_days >= 14:
        score -= 20
        reasons.append(f"no dashboard login for {idle_days} days")

    expansion = ""
    if limit_hits >= 100 and calls_now >= calls_before:
        expansion = (f"growing usage and {limit_hits} rate-limit hits/week — outgrowing the "
                     f"{row['plan']} plan; propose an upgrade call")

    return Health(row["customer_id"], row["company"], row["plan"], float(row["mrr_usd"]),
                  max(score, 0), reasons, "; ".join(actions) or "no action needed", expansion)


def load(path: Path) -> list[Health]:
    with path.open(newline="", encoding="utf-8") as f:
        return [score_account(r) for r in csv.DictReader(f)]


def format_report(accounts: list[Health]) -> str:
    order = {"AT RISK": 0, "WATCH": 1, "HEALTHY": 2}
    accounts = sorted(accounts, key=lambda a: (order[a.status], -a.mrr))
    lines = [f"{'Status':8} {'Score':>5} {'MRR':>6}  Customer (plan)", "-" * 72]
    for a in accounts:
        lines.append(f"{a.status:8} {a.score:5d} {a.mrr:6.0f}  {a.company} ({a.plan})")
        for r in a.reasons:
            lines.append(f"{'':22}- {r}")
    risky = [a for a in accounts if a.status == "AT RISK"]
    lines.append("-" * 72)
    lines.append(f"{len(risky)} at-risk accounts, ${sum(a.mrr for a in risky):,.0f} MRR at risk")
    growth = [a for a in accounts if a.expansion]
    if growth:
        lines.append("\nExpansion opportunities:")
        lines += [f"  + {a.company} ({a.plan}): {a.expansion}" for a in growth]
    return "\n".join(lines)


def alert_text(a: Health) -> str:
    return (f":rotating_light: *{a.company}* ({a.plan}, ${a.mrr:,.0f}/mo) health score {a.score}/100\n"
            + "\n".join(f"• {r}" for r in a.reasons)
            + f"\n*Next step:* {a.action}")


def post_webhook(url: str, text: str, fmt: str = "slack") -> None:
    payload = {"text": text} if fmt == "slack" else {"content": text.replace("*", "**")}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"webhook returned {resp.status}")


def main() -> int:
    p = argparse.ArgumentParser(description="Score customer health and alert on churn risk")
    p.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="usage export (see sample_usage.csv)")
    p.add_argument("--webhook", help="Slack or Discord incoming webhook URL; omit for a dry run")
    p.add_argument("--format", choices=["slack", "discord"], default="slack")
    args = p.parse_args()

    accounts = load(args.csv)
    print(format_report(accounts))

    risky = sorted((a for a in accounts if a.status == "AT RISK"), key=lambda a: -a.mrr)
    if not args.webhook:
        print("\n(dry run — alerts that would be sent:)\n")
        for a in risky:
            print(alert_text(a), "\n")
        return 0
    for a in risky:
        post_webhook(args.webhook, alert_text(a), args.format)
    print(f"\nPosted {len(risky)} alerts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
