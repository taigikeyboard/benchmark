"""A system's output -> units (one Hanji or one romanized syllable), and their distance to the reference."""

import re
import sys
import unicodedata
from functools import cache
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "corpus"))
import tl

SYLLABLES = frozenset((ROOT / "corpus/rules/syllables.txt").read_text(encoding="utf-8").split())
HANJI = r"[\u3400-\u9fff\U00020000-\U0003ffff]"
TOKEN = re.compile(rf"({HANJI})|({tl.LETTER}+)|(-+)|(\s+)|(.)", re.DOTALL)
FOLD = str.maketrans("臺", "台")


class Unit(NamedTuple):
    kind: str  # han, lo, or bad: anything that is neither, which matches nothing
    value: str  # a Hanji, or letters and tone digit
    neutral: bool = False  # `--` stands before it
    gap: str = ""  # what stands before it: "", " ", "-" or "--"


def legal(text: str) -> bool:
    key = tl.syllable(text)
    marks = sum(c in tl.TONES for c in unicodedata.normalize("NFD", text))
    stop = key[:-1].endswith(("p", "t", "k", "h"))
    return key[:-1] in SYLLABLES and marks <= 1 and stop == (key[-1] in "48")


@cache
def cuts(run: str) -> list[tuple[str, ...]]:
    """Every way to cut a run of letters into legal syllables."""
    out = [(run,)] if legal(run) else []
    for i in range(1, len(run)):
        if not unicodedata.combining(run[i]) and legal(run[:i]):
            out += [(run[:i], *rest) for rest in cuts(run[i:])]
    return out


def syllables(run: str) -> tuple[str, ...]:
    """A run of letters without a separator: itself, or its only cut; () when it has none or several."""
    run = unicodedata.normalize("NFC", run)
    if legal(run):
        return (run,)
    ways = cuts(run)
    return ways[0] if len(ways) == 1 else ()


def units(text: str) -> list[Unit]:
    out, gap = [], ""
    for han, run, hyphens, space, other in TOKEN.findall(unicodedata.normalize("NFC", text.strip())):
        if hyphens or space:
            gap = ("--" if len(hyphens) > 1 or gap == "--" else hyphens or gap or " ")
            continue
        neutral = gap == "--"
        if han:
            out.append(Unit("han", han.translate(FOLD), neutral, gap))
        elif run and (parts := syllables(run)):
            out += [Unit("lo", tl.syllable(p), neutral and not i, gap if not i else "") for i, p in enumerate(parts)]
        else:
            out.append(Unit("bad", run or other, neutral, gap))
        gap = ""
    if gap.startswith("-"):
        out.append(Unit("bad", gap))
    return out


def options(words: list[dict], form: str, *, toned: bool, scripts: bool = False) -> list[list[list[str]]]:
    """Per word, every accepted way to write it, as comparable units. `scripts`: for HL, only in the scripts
    the BONG rule allows the word. TL keeps the neutral tone's `--`; the others do not look at it."""
    out = []
    for w in words:
        ways = []
        script = w["script"] if form == "HL" and scripts else "either" if form == "HL" else "lo" if form == "TL" else "han"
        if script != "lo":
            ways += [list(h.translate(FOLD)) for h in w["hans"]]
        if script != "han":
            for key in w["keys"][:1] if toned else w["keys"]:
                parts = re.findall(r"(?:--)?[a-z]+\d", key)
                ways.append(parts if form == "TL" else [p.lstrip("-") for p in parts])
        if form == "HL" and "mixed" in w:  # one word in both scripts, as its author wrote it
            ways.append(w["mixed"])
        out.append(ways)
    return out


def comparable(found: list[Unit], form: str) -> list[str]:
    return [("\0" + u.value) if u.kind == "bad" else ("--" if u.neutral and form == "TL" and u.kind == "lo" else "") + u.value
            for u in found]


def distance(ways: list[list[list[str]]], found: list[str]) -> int:
    """The fewest insertions, deletions and substitutions of units to any accepted writing; 0 = right."""
    row = list(range(len(found) + 1))
    for options_of_word in ways:
        ends = []
        for way in options_of_word:
            now = row
            for unit in way:
                next_row = [now[0] + 1]
                for j, seen in enumerate(found):
                    next_row.append(min(now[j] + (unit != seen), now[j + 1] + 1, next_row[j] + 1))
                now = next_row
            ends.append(now)
        row = [min(column) for column in zip(*ends, strict=True)]
    return row[-1]


def letters(unit: str) -> str:
    return unit.lstrip("-").rstrip("0123456789")


def toneless(ways: list[list[list[str]]]) -> list[list[list[str]]]:
    return [[[letters(u) for u in way] for way in word] for word in ways]
