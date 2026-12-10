#!/usr/bin/env python3
"""Measure the support assistant's quality on a fixed set of real-style tickets.

Two scores per ticket:
  retrieval  - was the right KB article in the top 2 results?
  coverage   - does the drafted reply contain the facts a correct answer must include?

Run offline (default) or with Claude (`--llm`, needs ANTHROPIC_API_KEY).
Track these numbers over time: a KB or prompt change that lowers them is a regression.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from copilot.assistant import draft_reply  # noqa: E402
from copilot.kb import KnowledgeBase  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--llm", action="store_true", help="draft replies with Claude instead of the offline template")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()

    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    kb = KnowledgeBase()
    hit = covered = total_facts = 0
    rows = []
    for c in cases:
        d = draft_reply(c["ticket"], kb=kb, use_llm=args.llm, k=2)
        r_ok = c["expected_article"] in d.sources
        found = [m for m in c["must_mention"] if m.lower() in d.reply.lower()]
        hit += r_ok
        covered += len(found)
        total_facts += len(c["must_mention"])
        rows.append((r_ok, len(found), len(c["must_mention"]), c["ticket"], d))

    for r_ok, f, n, ticket, d in rows:
        flag = "PASS" if r_ok and f == n else "FAIL"
        print(f"[{flag}] retrieval={'ok' if r_ok else 'miss':4} facts={f}/{n}  {ticket[:62]}")
        if args.verbose and flag == "FAIL":
            print("       sources:", d.sources)
    print("-" * 80)
    print(f"Retrieval accuracy : {hit}/{len(cases)} ({hit / len(cases):.0%})")
    print(f"Fact coverage      : {covered}/{total_facts} ({covered / total_facts:.0%})")
    print(f"Engine             : {rows[0][4].engine}")
    return 0 if hit == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
