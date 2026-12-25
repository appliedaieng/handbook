"""Code similarity between submissions (fair-play check, see RULES.md).

Strips comments, docstrings and blank lines, renames every identifier to a
placeholder, then compares 5-token shingles with Jaccard similarity. Code that
also appears in the starter is removed first, so everyone who began from the
starter isn't flagged. Pairs at or above the threshold go to an editor.

    python -m aae similarity subs/alice subs/bob subs/cara --starter ../briefs/01-invoice-extraction/starter
"""
from __future__ import annotations

import io
import itertools
import keyword
import tokenize
from pathlib import Path

K = 5
SKIP = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
        tokenize.ENCODING, tokenize.ENDMARKER}


def tokens(source: str) -> list[str]:
    out, prev = [], None
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return source.split()
    for t in toks:
        if t.type in SKIP:
            prev = t
            continue
        if t.type == tokenize.STRING and (prev is None or prev.type in (tokenize.INDENT, tokenize.NEWLINE,
                                                                       tokenize.NL, tokenize.DEDENT)):
            prev = t  # docstring or bare string statement
            continue
        if t.type == tokenize.NAME and not keyword.iskeyword(t.string):
            out.append("ID")
        elif t.type == tokenize.NUMBER:
            out.append("NUM")
        elif t.type == tokenize.STRING:
            out.append("STR")
        else:
            out.append(t.string)
        prev = t
    return out


def shingles(toks: list[str], k: int = K) -> set[tuple]:
    return {tuple(toks[i:i + k]) for i in range(max(0, len(toks) - k + 1))}


def folder_source(path: Path) -> str:
    path = Path(path)
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*.py") if "__pycache__" not in p.parts)
    return "\n".join(p.read_text(errors="replace") for p in files)


def similarity(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def compare(folders: list[Path], starter: Path | None = None, threshold: float = 0.6) -> list[dict]:
    base = shingles(tokens(folder_source(starter))) if starter else set()
    sh = {str(f): shingles(tokens(folder_source(f))) - base for f in folders}
    rows = []
    for a, b in itertools.combinations(sh, 2):
        s = similarity(sh[a], sh[b])
        rows.append({"a": a, "b": b, "similarity": round(s, 3), "review": s >= threshold})
    return sorted(rows, key=lambda r: -r["similarity"])
