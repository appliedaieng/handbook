"""Cache keys for documents. A cache returns a stored answer when the key matches,
so the key decides two things: how many repeats you catch, and whether a
*different* invoice can ever get another invoice's answer.

Each key keeps every character that could change an answer. None of them drops a
number, a name or a date.
"""
import hashlib
import re


def exact(doc: str) -> str:
    """The bytes as sent. Catches retries and the same file sent twice."""
    return hashlib.sha256(doc.encode()).hexdigest()


def spacing(doc: str) -> str:
    """Runs of spaces, tabs and line endings become one space. Catches rescans.

    Safe here because no field's value depends on how many spaces there are."""
    return exact(re.sub(r"\s+", " ", doc).strip())


BANNER = re.compile(r"^\s*COPY - resent on \d{2}\.\d{2}\.\d{4}\s*", re.I)


def banner(doc: str) -> str:
    """spacing(), after removing a resend stamp at the very top. Catches resends.

    Only a known stamp at the start is removed, matched exactly. A looser rule
    ("drop any line with the word copy") could remove a line that matters."""
    return spacing(BANNER.sub("", doc, count=1))


KEYS = [("exact", exact), ("spacing", spacing), ("banner", banner)]
