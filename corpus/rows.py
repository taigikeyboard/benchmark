"""Draft sentences -> aligned rows, the three written forms, and the mechanical checks.

  uv run python corpus/rows.py sets/c1/source.txt sets/c1/rows.jsonl [--corpora <dir>]

A flag asks a person to look; it never drops a sentence.
"""

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import kautian
import script_table
import tl

ROOT = Path(__file__).resolve().parents[1]
CORPORA = ROOT.parent / "taigi-corpus/data/normalized"
OVERLAP = 8  # syllables shared with a corpus that make a sentence known
# Hanji of written Mandarin that Taiwanese text writes otherwise.
MANDARIN = set("不沒他她們很在這那哪嗎呢吧把被給找吃喝看說了還") - set("看了喝")


@cache
def other_dictionaries() -> dict[str, set[str]]:
    """Hanji -> the dictionaries besides the MOE's that list it."""
    out: dict[str, set[str]] = {}
    for source in ("chhoetaigi_taihoa", "chhoetaigi_itaigi", "pts_taigitv", "koktai"):
        for line in (CORPORA / f"{source}.jsonl").open(encoding="utf-8"):
            head = re.sub(r"\[.*?\]", "", json.loads(line)["text"].split("\n")[0]).strip()
            out.setdefault(head, set()).add(source)
    return out


class Scripts:
    """The rule table's class of a word, and the script its authors use most."""

    def __init__(self) -> None:
        lines = (ROOT / "corpus/rules/script.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.rows = {(r[0], r[1]): (r[5], float(r[4])) for r in (line.split("\t") for line in lines)}
        self.han, self.lo = script_table.frequent()

    def of(self, han: str, key: str) -> tuple[str, str]:
        word = self.han.get(han)
        if word is None or self.lo.get(key) != word:
            word = (han, key)
        if len(han) > 1 and key in kautian.by_hanji().get(han, ()):  # the table has all its readings under the first
            word = self.han.get(han) or (han, next(r for h, r in kautian.pairs() if h == han))
        kind, share = self.rows.get(word, ("han", 0.0))
        return kind, "lo" if share >= 0.5 else "han"


def parse_words(text: str, scripts: Scripts) -> list[dict]:
    words = []
    for word in text.split():
        han, reading = word.split("/")
        if not han or not tl.syllables(reading):
            raise ValueError(word)
        kind, prefer = scripts.of(han, tl.key(reading))
        hans, keys = kautian.accepted(han, tl.key(reading))
        words.append({"han": han, "tl": reading, "script": kind, "prefer": prefer if kind == "either" else kind,
                      "hans": hans, "keys": keys})
    return words


def parse(path: Path, scripts: Scripts) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, route, seed, zh, words, *alts = (f.strip() for f in line.split("|"))
        rows.append({"id": name, "register": name.rsplit("-", 1)[0], "route": route, "seed": seed, "zh": zh,
                     "words": parse_words(words, scripts),
                     "alts": [parse_words(alt, scripts) for alt in "".join(alts).split(";") if alt.strip()]})
    return rows


def forms(words: list[dict]) -> dict[str, str]:
    """The three written forms, each word in its preferred script for HL."""
    out = {"HAN": "".join(w["han"] for w in words), "TL": "", "HL": ""}
    for form in ("TL", "HL"):
        text, last_lo = "", False
        for w in words:
            lo = form == "TL" or w["prefer"] == "lo"
            part = w["tl"] if lo else w["han"]
            # only two romanized words need a space between them; `--` already separates
            text += (" " if lo and last_lo and not part.startswith("--") else "") + part
            last_lo = lo
        out[form] = text
    return out


def check(row: dict) -> list[str]:
    """What a proofreader should look at. The wording is part of the frozen sets and their checksums, so it stays."""
    flags, words = [], row["words"]
    for w in words:
        han, key = w["han"], tl.key(w["tl"])
        syllables = tl.syllables(w["tl"])
        if bad := [s for s in syllables if tl.bare(s) not in kautian.inventory()]:
            flags.append(f"音節不在教典：{w['tl']} {bad}")
        if len(syllables) != len(han):
            flags.append(f"字數與音節數不合：{han} {w['tl']}")
        source = kautian.pairs().get((han, key)) or kautian.pairs().get((han, key.lstrip("-")))
        w["src"] = "kautian" if source else ",".join(sorted(other_dictionaries().get(han, ()))) or "none"
        if not source:
            known = kautian.by_hanji().get(han)
            flags.append(f"教典無此讀音：{han} {w['tl']}（教典 {'、'.join(sorted(known))}）" if known
                         else f"教典無此詞：{han} {w['tl']}（其他辭典：{w['src']}）")
            if left := MANDARIN & set(han):
                flags.append(f"疑似華語用字：{han} {''.join(sorted(left))}")
        for better, others in kautian.variants().items():
            if han in others and (better, key) in kautian.pairs() and not source:
                flags.append(f"教典推薦用字為 {better}：{han}")
    n = sum(len(w["han"]) for w in words)
    if not 4 <= n <= 40:
        flags.append(f"長度 {n} 音節")
    return flags


TOKEN = re.compile(rf"{script_table.HAN}|{tl.WORD.pattern}(?:\d(?:--?[A-Za-z]+\d?)*)?|[^\s\w-]")


def scan(path: Path, wanted: dict[tuple[str, ...], set[str]]) -> dict[str, set[str]]:
    """Sentence ids -> the documents of one corpus file that contain one of their stretches."""
    reader, hits = script_table.Reader(), {}
    sizes, firsts = sorted({len(k) for k in wanted}), {k[0] for k in wanted}

    @cache
    def as_syllables(word: str) -> tuple[str, ...]:
        if re.search(r"\d", word):  # digit tones: `tsit8-khoo1`
            return tuple(s if s[-1].isdigit() else tl.syllable(s) for s in re.findall(r"[a-z]+\d?", word.lower()))
        return tuple(s.lstrip("-") for s in tl.syllables(word)) or (word,)

    @cache
    def as_hanji(word: str) -> tuple[str, ...]:
        known = reader.word_of_reading("-".join(as_syllables(word)))
        return tuple(known[0]) if known else (word,)

    for line in path.open(encoding="utf-8"):
        d = json.loads(line)
        for text in (d["text"], d["metadata"].get("parallel_poj") or ""):
            words = TOKEN.findall(text)
            for convert in (as_hanji, as_syllables):
                units = [u for w in words for u in (convert(w) if w[0].isalpha() and w[0] < "\u3400" or w[0] == "-" else (w,))]
                for i, u in enumerate(units):
                    if u in firsts:
                        for n in sizes:
                            for name in wanted.get(tuple(units[i:i + n]), ()):
                                hits.setdefault(name, set()).add(d["id"])
    return hits


def overlaps(rows: list[dict], corpora: Path) -> dict[str, list[str]]:
    """Sentences that share OVERLAP syllables (shorter ones: the whole sentence) with a corpus document.
    Compared as Hanji, with romanized words the reader knows rewritten, and as toned syllables."""
    wanted: dict[tuple[str, ...], set[str]] = {}
    for row in rows:
        han = [c for w in row["words"] for c in w["han"]]
        lo = [s.lstrip("-") for w in row["words"] for s in tl.syllables(w["tl"])]
        for units in (han, lo):
            n = min(OVERLAP, len(units))
            for i in range(len(units) - n + 1):
                wanted.setdefault(tuple(units[i:i + n]), set()).add(row["id"])
    hits: dict[str, set[str]] = {}
    files = sorted(corpora.glob("*.jsonl"), key=lambda f: -f.stat().st_size)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for found in pool.map(scan, files, [wanted] * len(files)):
            for name, documents in found.items():
                hits.setdefault(name, set()).update(documents)
    return {k: sorted(v) for k, v in hits.items()}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("draft", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--corpora", type=Path, default=CORPORA)
    a = p.parse_args()
    rows = parse(a.draft, Scripts())
    known = overlaps(rows, a.corpora) if a.corpora.is_dir() else sys.exit(f"no corpora at {a.corpora}")
    for row in rows:
        row["flags"] = check(row)
        if row["id"] in known:
            row["flags"].append(f"語料已有相同片段：{', '.join(known[row['id']][:3])}")
        row["forms"] = forms(row["words"])
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sources = Counter("kautian" if w["src"] == "kautian" else "other dictionaries" if w["src"] != "none" else "none" for r in rows for w in r["words"])
    print(f"{len(rows)} sentences, {sum(sources.values())} words {dict(sources)}, {sum(bool(r['flags']) for r in rows)} flagged")
    for r in rows:
        for f in r["flags"]:
            print(f"{r['id']}\t{f}")


if __name__ == "__main__":
    main()
