"""The MOE's dictionary of frequently used Taiwanese, read from its ODS dump."""

import json
import re
from collections import defaultdict
from functools import cache
from pathlib import Path

import tl

ROOT = Path(__file__).resolve().parents[1]
ODS = ROOT.parent / "taigi-corpus/sources/moe_kautian/raw/kautian.ods"
CACHE = ROOT / "build/kautian.json"


@cache
def sheets() -> dict[str, list[list]]:
    """Every sheet's rows without the header, cached as JSON."""
    if not CACHE.exists() or CACHE.stat().st_mtime < ODS.stat().st_mtime:
        from python_calamine import CalamineWorkbook

        book = CalamineWorkbook.from_path(str(ODS))
        CACHE.parent.mkdir(exist_ok=True)
        rows = {n: book.get_sheet_by_name(n).to_python()[1:] for n in book.sheet_names}
        CACHE.write_text(json.dumps(rows, ensure_ascii=False, default=str), encoding="utf-8")
    return json.loads(CACHE.read_text(encoding="utf-8"))


def clean(hanji: str) -> str:
    return re.sub(r"【.*?】", "", str(hanji)).strip()


def readings(text: str) -> list[str]:
    return [r.strip() for r in str(text).split("/") if r.strip()]


@cache
def pairs() -> dict[tuple[str, str], str]:
    """(Hanji, reading key) -> where the dictionary has it: `詞目` first, then the other readings, then
    the word pairs it collects from its examples and dialect table (`漢字羅馬字對應`)."""
    s, out = sheets(), {}
    names = {r[0]: clean(r[2]) for r in s["詞目"]}
    for r in s["詞目"]:
        for reading in readings(r[3]):
            out.setdefault((clean(r[2]), tl.key(reading)), "詞目")
    for sheet in ("又唸作", "合音唸作", "俗唸作"):
        for r in s[sheet]:
            for reading in readings(r[2]):
                out.setdefault((names.get(r[0], clean(r[1])), tl.key(reading)), sheet)
    for r in s["漢字羅馬字對應"]:
        for reading in readings(r[1]):
            out.setdefault((clean(r[0]), tl.key(reading)), str(r[2]).split(",")[0])
    return out


@cache
def by_hanji() -> dict[str, set[str]]:
    out = defaultdict(set)
    for hanji, reading in pairs():
        out[hanji].add(reading)
    return dict(out)


@cache
def by_reading() -> dict[str, set[str]]:
    out = defaultdict(set)
    for hanji, reading in pairs():
        out[reading].add(hanji)
    return dict(out)


@cache
def inventory() -> set[str]:
    """Every toneless syllable the dictionary writes."""
    return {tl.bare(s) for _, reading in pairs() for s in re.findall(r"[a-z]+\d", reading)}


@cache
def _entries() -> tuple[dict[str, dict[str, None]], dict[str, set[str]]]:
    """Entry id -> its readings (the main one first), and its 異用字."""
    s, sounds, others = sheets(), defaultdict(dict), defaultdict(set)
    for r in s["詞目"]:
        for reading in readings(r[3]):
            sounds[r[0]][tl.key(reading)] = None
    for sheet in ("又唸作", "俗唸作"):
        for r in s[sheet]:
            for reading in readings(r[2]):
                sounds[r[0]][tl.key(reading)] = None
    for entry, _, other in s["異用字"]:
        others[entry].add(clean(other))
    return sounds, others


def accepted(hanji: str, reading: str) -> tuple[list[str], list[str]]:
    """What else writes this word: the 異用字 of the entries with this Hanji and reading, and those entries'
    other readings that the same toneless keys give."""
    sounds, others = _entries()
    hans, keys = {hanji: None}, {reading: None}
    for r in sheets()["詞目"]:
        if clean(r[2]) != hanji or not {reading, reading.lstrip("-")} & set(sounds[r[0]]):
            continue
        hans |= dict.fromkeys(sorted(others[r[0]]))
        for other in sounds[r[0]]:
            if re.sub(r"\d", "", other) == re.sub(r"\d", "", reading):
                keys[other] = None
    return list(hans), list(keys)


@cache
def variants() -> dict[str, set[str]]:
    """Recommended Hanji -> its 異用字."""
    out = defaultdict(set)
    for _, hanji, other in sheets()["異用字"]:
        out[clean(hanji)].add(clean(other))
    return dict(out)


if __name__ == "__main__":  # the scorer's syllable table, so that scoring needs no dictionary
    (ROOT / "corpus/rules/syllables.txt").write_text("\n".join(sorted(inventory())) + "\n", encoding="utf-8")
