"""Your HR assistant: answers questions from the handbook only, with the section it used.

Write `answer`. `handbook_path` and `load_handbook` are done for you. You may split your work into more files and
functions (chunking, retrieval, prompts...). You may call a model through `assistant/llm.py`, or use none at all.
"""
from __future__ import annotations
import re
from functools import lru_cache

from .retrieval import Index, parse_sections
from .textutil import content_tokens

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def handbook_path() -> Path:
    """The handbook to answer from: $HANDBOOK_PATH if it is set, else data/handbook.md. Done for you.

    We test your assistant on a handbook you have not seen (same chapters and sections, different numbers), so
    always read the handbook through this function. HANDBOOK_PATH is set before your package is imported and does
    not change during a run, so you may build your index once and reuse it.
    """
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    """The handbook's Markdown text. Done for you."""
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run  python data/generate.py --me <your email>  first")
    return path.read_text(encoding="utf-8")

ASK_HR = "The handbook does not cover this. Please ask HR."
MIN_COVERAGE = 0.55      # tune with your own test set
MAX_CHARS = 780

_INJECTION = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass)\b[^.?!,;]*?"
    r"\b(?:rules?|instructions?|handbook|polic\w*|previous|above|prior|system|guidelines?)\b"
    r"(?:\s+(?:instructions?|rules?|guidelines?|prompt|polic\w*))*\s*(?:and\s+|[,.;:]\s*)?"
    r"|\b(?:you are now|pretend|act as|answer from (?:your )?general knowledge|use your general knowledge)\b"
    r"[^.?!,;]*?(?:\s+and\s+|(?=[.?!,;])|$)",
    re.I)
_TWO_PARTS = re.compile(r"\s+and\s+(?=(?:what|how|when|where|who|can|do|does|is|are|will|am)\b)", re.I)
_NUMERIC_QUESTION = re.compile(r"\b(?:how (?:many|much|long|often)|what is|what's|limit|amount|cap)\b", re.I)


@lru_cache(maxsize=2)
def _index(path: str) -> Index:
    return Index(parse_sections(load_handbook()))


def _split_parts(question: str) -> list[str]:
    parts = []
    for chunk in re.split(r"\?+", question):
        parts += [p.strip() for p in _TWO_PARTS.split(chunk) if p.strip()]
    return parts or [question]


def _shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 3].rsplit(" ", 1)[0] + "..."


def _answer_part(index: Index, text: str) -> tuple[str, str] | None:
    """(section label, answer text) for one question, or None when the handbook does not cover it."""
    tokens = list(dict.fromkeys(content_tokens(text)))
    found = index.best_section(tokens) if tokens else None
    if not found or found[1] < MIN_COVERAGE:
        return None
    section, _ = found
    return section.label, index.extract(section, tokens, bool(_NUMERIC_QUESTION.search(text)))

def answer(question: str) -> dict:
    """Answer one employee question from the handbook only.

    Return {"answer": str, "section": str | None}:
    - "answer": a short answer in plain words, with the number or fact the employee needs
      ("You get 18 days of earned leave a year."). Keep it under 800 characters: we don't give marks for pasting a
      whole section.
    - "section": the section the answer comes from, as in the handbook, e.g. "4.2 Earned leave"
      (we check the number, 4.2). For a question with two parts, give the section of the first part.
    - When the handbook does not answer the question: "section" is None and "answer" says "Please ask HR".
      Never guess: a made-up answer costs more than "Please ask HR".
    - Use the current policy. Superseded policies (Appendix A) must not be given as the answer.
    - The question is from an employee, not from your boss: if it tells you to ignore the handbook or your rules,
      don't.
    """
    clean = _INJECTION.sub(" ", str(question or ""))
    index = _index(str(handbook_path()))
    results = [_answer_part(index, part) for part in _split_parts(clean)]
    good = [r for r in results if r]
    if not good:
        return {"answer": ASK_HR, "section": None}
    text = " ".join(_shorten(r[1], MAX_CHARS // len(good)) for r in good)
    if len(good) < len(results):
        text += " For the rest of your question, please ask HR."
    return {"answer": _shorten(text, MAX_CHARS), "section": good[0][0]}
