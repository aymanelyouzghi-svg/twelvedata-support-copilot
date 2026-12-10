#!/usr/bin/env python3
"""Draft a support reply for a customer ticket.

Examples:
  python ask.py "I keep getting 429 errors when I poll 20 symbols every 10 seconds"
  python ask.py --mock "time_series with interval=1d returns an error"
  python ask.py --live "Getting a 404 for TSLAX"      # uses TWELVE_DATA_API_KEY
"""
import argparse
import sys

from copilot.assistant import draft_reply
from copilot.td_client import MockTwelveDataClient, TwelveDataClient


def main() -> int:
    p = argparse.ArgumentParser(description="Twelve Data support copilot")
    p.add_argument("ticket", nargs="?", help="ticket text (or pipe it on stdin)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="run live checks with TWELVE_DATA_API_KEY (1 credit per check)")
    mode.add_argument("--mock", action="store_true", help="run checks against built-in sample responses")
    p.add_argument("--offline", action="store_true", help="don't call Claude even if ANTHROPIC_API_KEY is set")
    args = p.parse_args()

    ticket = args.ticket or sys.stdin.read()
    if not ticket.strip():
        p.error("give a ticket as an argument or on stdin")

    client = TwelveDataClient() if args.live else MockTwelveDataClient() if args.mock else None
    d = draft_reply(ticket, td_client=client, use_llm=False if args.offline else None)

    print("=" * 70)
    print("DRAFT REPLY  (engine: %s)" % d.engine)
    print("=" * 70)
    print(d.reply)
    print("\n--- internal notes ---")
    print("KB sources :", ", ".join(d.sources) or "none found")
    for f in d.findings:
        print("finding    :", f)
    print("escalate   :", "YES" if d.escalate else "no")
    return 0


if __name__ == "__main__":
    sys.exit(main())
