"""Load the markdown knowledge base and find the articles most relevant to a ticket.

Uses a small TF-IDF ranker with no external dependencies, so it runs anywhere.
Words listed on an article's `tags:` line count extra, which keeps retrieval
predictable for common support topics (error codes, limits, intervals...).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

KB_DIR = Path(__file__).resolve().parent.parent / "kb"
TAG_WEIGHT = 3.0
STOPWORDS = set(
    "a an and are as at be but by can do does for from get getting got how i if in is it its "
    "me my of on or our so that the this to was we what when why with you your keep keeps".split()
)


def stem(word: str) -> str:
    """Very light stemming so 'disconnects', 'disconnecting' and 'disconnected' match."""
    if len(word) > 4 and not word.isdigit() and "_" not in word:
        for suffix in ("ing", "ed", "es", "s"):
            if word.endswith(suffix) and len(word) - len(suffix) >= 4:
                return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9_/]+", text.lower())
    out = []
    for t in tokens:
        if t in STOPWORDS:
            continue
        out.append(stem(t))
        if "/" in t:  # "eur/usd" also matches "eur" and "usd"; "/time_series" -> "time_series"
            out.extend(stem(p) for p in t.split("/") if p)
    return out


@dataclass
class Article:
    slug: str
    title: str
    body: str
    tags: list[str] = field(default_factory=list)

    def weighted_terms(self) -> dict[str, float]:
        counts: dict[str, float] = {}
        for t in tokenize(self.title + " " + self.body):
            counts[t] = counts.get(t, 0) + 1.0
        for tag in self.tags:
            for t in tokenize(tag):
                counts[t] = counts.get(t, 0) + TAG_WEIGHT
        return counts


def load_articles(kb_dir: Path = KB_DIR) -> list[Article]:
    articles = []
    for path in sorted(kb_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        tags_match = re.search(r"^tags:\s*(.+)$", text, re.MULTILINE)
        body = re.sub(r"^tags:.*$", "", text, flags=re.MULTILINE).strip()
        articles.append(
            Article(
                slug=path.stem,
                title=title_match.group(1).strip() if title_match else path.stem,
                body=body,
                tags=[t.strip() for t in tags_match.group(1).split(",")] if tags_match else [],
            )
        )
    return articles


class KnowledgeBase:
    def __init__(self, articles: list[Article] | None = None):
        self.articles = articles if articles is not None else load_articles()
        self._vectors = [a.weighted_terms() for a in self.articles]
        n = len(self.articles)
        df: dict[str, int] = {}
        for vec in self._vectors:
            for term in vec:
                df[term] = df.get(term, 0) + 1
        self._idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[Article, float]]:
        q_terms = tokenize(query)
        scored = []
        for article, vec in zip(self.articles, self._vectors):
            score = 0.0
            for t in q_terms:
                if t in vec:
                    score += (1 + math.log(vec[t])) * self._idf.get(t, 0.0)
            if score > 0:
                scored.append((article, round(score, 3)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]
