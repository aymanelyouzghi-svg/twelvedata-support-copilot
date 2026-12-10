"""Turn a customer ticket into a draft reply, internal notes and an escalation flag.

With ANTHROPIC_API_KEY set, Claude writes the reply grounded ONLY in the retrieved
knowledge-base articles and diagnostic findings. Without it, an offline template
builds the draft from the same material, so the tool always works.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from .diagnostics import DiagnosticReport, diagnose
from .kb import Article, KnowledgeBase, tokenize

DEFAULT_MODEL = os.environ.get("COPILOT_MODEL", "claude-haiku-5-5")

SYSTEM_PROMPT = """You are a support agent for Twelve Data, a financial market data API.
Write a reply to the customer using ONLY the facts in the knowledge base excerpts and
diagnostic findings provided. Rules:
- Be friendly, direct and short (max ~150 words). Lead with the most likely cause and fix.
- Give concrete next steps (exact parameter values, endpoint names).
- Never invent limits, prices, plan names or features that are not in the excerpts.
- If the excerpts don't answer the question, say you'll check with the team instead of guessing.
- Never ask the customer to paste their full API key.
Return the customer reply only."""


@dataclass
class SupportDraft:
    reply: str
    sources: list[str]
    findings: list[str]
    escalate: bool
    engine: str


def _context(articles: list[Article], report: DiagnosticReport) -> str:
    parts = [f"### KB: {a.title}\n{a.body}" for a in articles]
    if report.findings:
        parts.append("### Diagnostic findings\n" + "\n".join(f"- {f}" for f in report.findings))
    return "\n\n".join(parts)


def _relevant_lines(ticket: str, article: Article, n: int = 4) -> list[str]:
    """Pick the article lines that share the most words with the ticket, kept in article order."""
    q = set(tokenize(ticket))
    codes = set(re.findall(r"\b\d{3}\b", ticket))
    candidates = []
    for i, raw in enumerate(article.body.splitlines()):
        line = raw.strip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            # keep only error-table rows for codes the customer mentioned
            if cells and cells[0] in codes:
                candidates.append((99, i, f"{cells[0]}: {cells[1]}. {cells[2]}"))
            continue
        if not line or line.startswith(("#", "```", "{", "}", '"')):
            continue
        score = len(q & set(tokenize(line)))
        if re.match(r"\d+\.\s", line):  # numbered fix steps are what customers act on
            score += 1
        candidates.append((score, i, line))
    best = sorted(candidates, key=lambda c: (-c[0], c[1]))[:n]
    return [line for _, _, line in sorted(best, key=lambda c: c[1])]


def _troubleshooting_steps(ticket: str, article: Article, n: int = 6) -> list[str]:
    """If the customer quotes an error code and the article has a section for it, use that section."""
    codes = set(re.findall(r"\b\d{3}\b", ticket))
    out, inside = [], False
    for raw in article.body.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            inside = any(c in line for c in codes)
            continue
        if inside and re.match(r"(-|\d+\.)\s", line):
            out.append(line)
    return out[:n]


def _bullet(line: str) -> str:
    return "- " + re.sub(r"^(-|\d+\.)\s+", "", line)


def _offline_reply(ticket: str, articles: list[Article], report: DiagnosticReport) -> str:
    if not articles and not report.findings:
        return ("Thanks for reaching out! I want to make sure I give you the right answer, "
                "so I'm checking this with the team and will get back to you shortly.")
    lines = ["Hi, thanks for reaching out!", ""]
    if report.findings:
        lines.append("Here's what I found:")
        lines += [f"- {f}" for f in report.findings]
        lines.append("")
    if articles:
        top = articles[0]
        lines.append(f"This looks related to **{top.title}**. Key points:")
        picked = _troubleshooting_steps(ticket, top) or _relevant_lines(ticket, top)
        lines += [_bullet(l) for l in picked]
        lines.append("")
    lines.append("Let me know if that solves it — happy to dig deeper with the request you're sending "
                 "(please remove your API key before sharing).")
    return "\n".join(lines)


def _claude_reply(ticket: str, context: str, model: str) -> str:
    import anthropic  # imported lazily so offline mode needs no dependencies

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model,
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"{context}\n\n### Customer ticket\n{ticket}"}],
    )
    return "".join(block.text for block in msg.content if getattr(block, "type", "") == "text").strip()


def draft_reply(ticket: str, kb: KnowledgeBase | None = None, td_client=None,
                use_llm: bool | None = None, model: str = DEFAULT_MODEL, k: int = 2) -> SupportDraft:
    kb = kb or KnowledgeBase()
    hits = kb.search(ticket, k=k)
    articles = [a for a, _ in hits]
    report = diagnose(ticket, client=td_client)
    if use_llm is None:
        use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if use_llm:
        reply = _claude_reply(ticket, _context(articles, report), model)
        engine = f"claude ({model})"
    else:
        reply = _offline_reply(ticket, articles, report)
        engine = "offline template"
    return SupportDraft(reply=reply, sources=[a.slug for a in articles], findings=report.findings,
                        escalate=report.escalate or not articles, engine=engine)
