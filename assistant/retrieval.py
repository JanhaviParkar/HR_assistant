"""Split the handbook into sections, rank them with BM25, and pull out the best sentences."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .textutil import content_tokens, synonyms

HEADING = re.compile(r"^###\s+(\S+)\s+(.+?)\s*$")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9₹(])")
TITLE_WEIGHT = 3


@dataclass
class Section:
    sid: str
    title: str
    units: list[str]
    counts: Counter
    length: int

    @property
    def label(self) -> str:
        return f"{self.sid} {self.title}"


def split_units(body: str) -> list[str]:
    """Sentences, bullet lines, and table rows (written as 'Header: value; Header: value')."""
    units: list[str] = []
    for block in re.split(r"\n\s*\n", body):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if lines and lines[0].startswith("|"):
            rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in lines]
            for row in rows[2:]:
                units.append("; ".join(f"{h}: {c}" for h, c in zip(rows[0], row)))
            continue
        for line in lines:
            line = re.sub(r"^(?:-|\d+\.)\s+", "", line)
            units += [s for s in SENTENCE_SPLIT.split(line) if s]
    return units


def make_section(sid: str, title: str, body: str, chapter: str = "") -> Section:
    counts = Counter(content_tokens(body))
    for token in content_tokens(title):
        counts[token] += TITLE_WEIGHT
    for token in content_tokens(re.sub(r"^\d+\.\s*", "", chapter)):   # chapter title = light context
        counts[token] += 1
    return Section(sid, title, split_units(body), counts, sum(counts.values()))


def parse_sections(text: str) -> list[Section]:
    """Every '### x.y Title' section. Appendix A (superseded policies) is left out on purpose."""
    raw: list[list | None] = []
    chapter = ""
    for line in text.splitlines():
        match = HEADING.match(line)
        if line.startswith("## "):
            chapter = line[3:].strip()
            raw.append(None)                      # chapter heading: its intro is not a section
        elif match:
            raw.append([match[1], match[2], [], chapter])
        elif raw and raw[-1] is not None:
            raw[-1][2].append(line)
    return [make_section(r[0], r[1], "\n".join(r[2]).strip(), r[3])
            for r in raw if r is not None and not r[0].startswith("A.")]

class Index:
    def __init__(self, sections: list[Section]):
        self.sections = sections
        self.n = len(sections)
        self.df: Counter = Counter()
        for s in sections:
            self.df.update(s.counts.keys())
        self.avg_len = sum(s.length for s in sections) / max(self.n, 1)

    def idf(self, token: str) -> float:
        df = self.df.get(token, 0)           # unknown words get the highest weight
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def _bm25(self, weights: dict[str, float], s: Section, k1: float = 1.5, b: float = 0.75) -> float:
        score = 0.0
        for token, w in weights.items():
            tf = s.counts.get(token, 0)
            if tf:
                score += w * self.idf(token) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * s.length / self.avg_len))
        return score

    def coverage(self, tokens: list[str], s: Section) -> float:
        """Share of the question's (idf-weighted) words that the section contains, synonyms included."""
        total = got = 0.0
        for t in tokens:
            w = self.idf(t)
            total += w
            if t in s.counts or any(x in s.counts for x in synonyms(t)):
                got += w
        return got / total if total else 0.0

    def best_section(self, tokens: list[str]) -> tuple[Section, float] | None:
        weights: dict[str, float] = {}
        for t in tokens:
            weights[t] = 1.0
            for x in synonyms(t):
                weights.setdefault(x, 0.5)
        ranked = sorted(((self._bm25(weights, s), s) for s in self.sections), key=lambda p: -p[0])[:5]
        if not ranked or ranked[0][0] <= 0:
            return None
        scored = [(score * (0.5 + self.coverage(tokens, s)), s) for score, s in ranked]
        _, section = max(scored, key=lambda p: p[0])
        return section, self.coverage(tokens, section)

    def extract(self, section: Section, tokens: list[str], wants_number: bool) -> str:
        """The one or two units of the section that best match the question."""
        scored = []
        for i, unit in enumerate(section.units):
            unit_tokens = set(content_tokens(unit))
            score = sum(self.idf(t) if t in unit_tokens else 0.6 * self.idf(t) if unit_tokens & synonyms(t) else 0
                        for t in tokens)
            if wants_number and re.search(r"\d", unit):
                score *= 1.15
            if unit.lower().startswith(("example", "how to")):
                score *= 0.8
            scored.append((score, i, unit))
        if not scored:
            return section.title
        best = max(scored, key=lambda x: (x[0], -x[1]))
        others = [x for x in scored if x is not best]
        chosen = [best]
        if others and best[0] > 0:
            second = max(others, key=lambda x: (x[0], -x[1]))
            if second[0] >= 0.7 * best[0]:
                chosen.append(second)
        return " ".join(u for _, _, u in sorted(chosen, key=lambda x: x[1]))