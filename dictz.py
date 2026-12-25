"""dictz: offline dictionary lookup over plain TSV dictionary files.

Dictionary format: one entry per line, TAB-separated:
    word<TAB>part-of-speech<TAB>definition
Multiple lines per word are allowed (multiple senses). Lines starting with
# are comments.
"""

from __future__ import annotations

import sys
import unicodedata
from dataclasses import dataclass


@dataclass
class Entry:
    word: str
    pos: str
    definition: str


def _norm(word: str) -> str:
    """Casefold + strip accents so 'Café' matches 'cafe'."""
    text = unicodedata.normalize("NFD", word.strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def load_dictionary(path: str) -> list[Entry]:
    entries: list[Entry] = []
    with open(path, encoding="utf-8-sig") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t", 2)
            if len(parts) < 2:
                raise ValueError(f"{path}:{line_no}: expected word<TAB>pos<TAB>definition")
            if not any(p.strip() for p in parts):
                continue  # blank-ish line
            word = parts[0].strip()
            pos = parts[1].strip() if len(parts) > 2 else ""
            definition = parts[-1].strip()
            if not word:
                raise ValueError(f"{path}:{line_no}: empty word")
            entries.append(Entry(word=word, pos=pos, definition=definition))
    return entries


def _levenshtein(a: str, b: str, cap: int) -> int:
    """Bounded Levenshtein distance (early exit over cap)."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        best = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            cur.append(v)
            best = min(best, v)
        if best > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def lookup(entries: list[Entry], query: str) -> list[Entry]:
    """Exact (case/accent-insensitive) matches."""
    q = _norm(query)
    return [e for e in entries if _norm(e.word) == q]


def prefix(entries: list[Entry], query: str) -> list[Entry]:
    q = _norm(query)
    return [e for e in entries if _norm(e.word).startswith(q)]


def fuzzy(entries: list[Entry], query: str, max_distance: int = 2) -> list[Entry]:
    """Fuzzy matches ordered by (distance, word). Exact matches excluded."""
    q = _norm(query)
    scored = []
    for e in entries:
        nw = _norm(e.word)
        if nw == q:
            continue
        d = _levenshtein(nw, q, max_distance)
        if d <= max_distance:
            scored.append((d, nw, e))
    scored.sort(key=lambda t: (t[0], t[1]))
    return [e for _, _, e in scored]


USAGE = """dictz 1.0.0 - offline dictionary lookup over TSV files

USAGE:
    dictz [options] QUERY [DICT_FILE]

OPTIONS:
    -m, --mode MODE     exact | prefix | fuzzy (default: auto — exact first,
                        then prefix, then fuzzy <= 2 edits)
    -f, --fuzzy-max N   fuzzy edit distance cap (default 2)
    --dict FILE         dictionary path (default: ~/.dictz/dict.tsv)
    -h, --help          this help

DICTIONARY FORMAT (TSV, one sense per line):
    word<TAB>part-of-speech<TAB>definition
"""


def main(argv: list[str] | None = None) -> int:
    import os

    args = list(sys.argv[1:] if argv is None else argv)
    mode = "auto"
    fuzzy_max = 2
    dict_path = os.environ.get("DICTZ_PATH") or os.path.expanduser("~/.dictz/dict.tsv")
    query_parts: list[str] = []

    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            print(USAGE)
            return 0
        if a in ("-m", "--mode"):
            i += 1
            if i >= len(args) or args[i] not in ("exact", "prefix", "fuzzy", "auto"):
                print("dictz: --mode needs exact|prefix|fuzzy|auto", file=sys.stderr)
                return 2
            mode = args[i]
        elif a in ("-f", "--fuzzy-max"):
            i += 1
            if i >= len(args) or not args[i].isdigit():
                print("dictz: --fuzzy-max needs a number", file=sys.stderr)
                return 2
            fuzzy_max = int(args[i])
        elif a == "--dict":
            i += 1
            if i >= len(args):
                print("dictz: --dict needs a path", file=sys.stderr)
                return 2
            dict_path = args[i]
        else:
            query_parts.append(a)
        i += 1

    if not query_parts:
        print("dictz: no query (try --help)", file=sys.stderr)
        return 2
    query = " ".join(query_parts)

    try:
        entries = load_dictionary(dict_path)
    except OSError as e:
        print(f"dictz: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"dictz: {e}", file=sys.stderr)
        return 1

    if mode == "exact":
        hits = lookup(entries, query)
    elif mode == "prefix":
        hits = prefix(entries, query)
    elif mode == "fuzzy":
        hits = fuzzy(entries, query, fuzzy_max)
    else:  # auto
        hits = lookup(entries, query) or prefix(entries, query) or fuzzy(entries, query, fuzzy_max)

    if not hits:
        print(f"no results for {query!r}")
        return 1
    for e in hits:
        pos = f" ({e.pos})" if e.pos else ""
        print(f"{e.word}{pos}: {e.definition}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
