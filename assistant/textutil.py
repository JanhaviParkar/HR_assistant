"""Small text helpers: tokenising, a tiny stemmer, stop words and synonyms."""
from __future__ import annotations

import re

STOP = frozenset("""a an the is are was were be been am do does did i me my we our you your it its of to in on at for
from with by about as and or but if then than that this these those there what whats which who whom when where why how
many much can could should would will shall may might get gets got have has had need take give also any some per tell
please long often allowed policy handbook rule rules company employee amount number""".split())

_GROUPS = [
    ("wedding", "marriage", "married", "marry"),
    ("wfh", "remote", "remotely", "home", "hybrid"),
    ("vacation", "earned", "annual", "pto"),
    ("sick", "ill", "illness", "unwell", "fever", "doctor"),
    ("maternity", "pregnant", "pregnancy", "childbirth", "baby"),
    ("paternity", "father", "newborn"),
    ("resign", "resignation", "quit", "notice", "exit", "relieving"),
    ("salary", "payslip", "wage", "payroll"),
    ("laptop", "computer", "notebook"),
    ("insurance", "mediclaim", "hospital", "health"),
    ("travel", "trip"),
    ("reimburse", "reimbursement", "claim", "expense"),
    ("dress", "clothes", "attire", "clothing"),
    ("referral", "refer"),
    ("probation", "probationary", "confirmation"),
    ("internet", "wifi", "broadband"),
    ("phone", "mobile", "smartphone"),
    ("training", "course", "certification", "learning"),
    ("floating", "optional"),
    ("compensatory", "comp", "compoff"),
    ("grade", "level", "band"),
    ("ram", "memory"),
    ("developer", "engineer", "programmer", "coder"),
]


def stem(word: str) -> str:
    """Very small stemmer: leaves/leave -> leav, days -> day."""
    if word.isdigit() or len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("sses"):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    for suffix in ("ing", "ed"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if word.endswith("e") and len(word) > 3:
        word = word[:-1]
    return word


def words(text: str) -> list[str]:
    """Lower-case words; '1,500' becomes '1500'."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    return re.findall(r"[a-z0-9]+", text)


def content_tokens(text: str) -> list[str]:
    """Stemmed words without stop words."""
    return [stem(w) for w in words(text) if w not in STOP]


def _build_synonyms() -> dict[str, set[str]]:
    table: dict[str, set[str]] = {}
    for group in _GROUPS:
        stems = {stem(w) for w in group}
        for s in stems:
            table.setdefault(s, set()).update(stems - {s})
    return table


_SYNONYMS = _build_synonyms()


def synonyms(token: str) -> set[str]:
    return _SYNONYMS.get(token, set())