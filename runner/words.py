"""Asks each input method's engine for single words: which candidate the word is, and how many words its dictionary has.

  uv run python runner/words.py --build                  the word list -> sets/w1/words.tsv
  uv run python runner/words.py systems/<name>.json ...  -> results/w1/<system>.tsv and .json

The list is every word of c2's sentences, with each Hanji that c2 accepts for it, typed without tones and with them.
Only the Hanji counts, and 臺 is 台, as in c2; the engines are those of engine.py.
"""

import argparse
import contextlib
import csv
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import engine
import keys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "score"))
import text as scoring

LIST, OUT = ROOT / "sets/w1/words.tsv", ROOT / "results/w1"


def write(path: Path, head: list[str], rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join("\t".join(map(str, r)) + "\n" for r in [head, *rows]), encoding="utf-8")


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def build() -> None:
    text, tones = defaultdict(set), defaultdict(set)
    for line in (ROOT / "sets/c2/rows.jsonl").read_text(encoding="utf-8").splitlines():
        for word in json.loads(line)["words"]:
            item = word["han"], keys.typed([word], toned=False)
            text[item] |= {word["han"], *word["hans"]}
            tones[item].add(keys.typed([word], toned=True))
    rows = [("|".join(sorted(hans)), typed, "|".join(sorted(tones[han, typed]))) for (han, typed), hans in sorted(text.items())]
    write(LIST, ["han", "keys", "toned"], rows)
    print(len(rows), "words")


def by_syllables(pairs: set[tuple[str, str]]) -> dict[str, int]:
    """Different (word, reading) pairs, by the number of syllables."""
    counts = Counter(len(re.findall(r"[^\s-]+", reading)) for _, reading in pairs)
    return {"1": counts[1], "2": counts[2], "3": counts[3], "4+": sum(n for k, n in counts.items() if k > 3)}


def size(system: dict) -> dict:
    """The dictionary that the input method ships, read from its own file; Hakka words are left out."""
    if system["engine"] == "taigikeyboard":
        source = ROOT / "build/taigikeyboard"
        settings = (source / "desktop/crates/taigi-desktop-core/src/settings/engine_settings.rs").read_text(encoding="utf-8")
        defaults = dict(re.findall(r"(\w+): (true|false),", settings.split("pub const DEFAULT: Self = Self {\n        kautian: ")[1].split("}")[0]))
        defaults["kautian"] = "true"
        on = [k for k, v in defaults.items() if v == "true"]
        with (source / "dictionary/output/dictionary.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        used = [r for r in rows if any(r[k] == "True" for k in on)]
        return {"default": by_syllables({(r["hanzi"], r["tl"]) for r in used}), "all": by_syllables({(r["hanzi"], r["tl"]) for r in rows}), "default_sources": on}
    app = Path(system["app"]).expanduser() / "Contents"
    if system["engine"] == "taigihakka":
        with contextlib.closing(sqlite3.connect(f"file:{app}/Resources/Talmage.db?mode=ro&immutable=1", uri=True)) as db:
            return {"default": by_syllables({(value, reading) for reading, value in db.execute("select reading, value from words")})}
    # tailo.tab: after its index, each record holds the word and its reading, both ended by a zero byte.
    data = (app / "Frameworks/TailoEngine.framework/Resources/tailo.tab").read_bytes()
    character = rb"(?:[\xe2-\xef][\x80-\xbf]{2}|\xf0[\x90-\xbf][\x80-\xbf]{2})"
    records = re.findall(rb"(" + character + rb"(?:" + character + rb"|[\x20-\x7e]|[\xc3-\xcf][\x80-\xbf])*)\x00([A-Za-z\xc3-\xcd\xe1\xe2\x80-\xbf \-,'./]+)\x00", data)
    stated = int.from_bytes(data[20:24], "little")
    if not stated - 10 <= len(records) <= stated:
        raise SystemExit(f"tailo.tab states {stated} words, {len(records)} were read")
    return {"default": by_syllables({(w.decode(), r.decode()) for w, r in records}), "stated": stated}


def rank(candidates: list[str], accepted: set[str]) -> int:
    """The word's place among the different candidates, from 1; 0 when it is not there."""
    different = dict.fromkeys(re.sub(r" \(.*\)|\u200b", "", c).strip().translate(scoring.FOLD) for c in candidates)
    return next((i for i, c in enumerate(different, 1) if c in accepted), 0)


def measure(path: Path) -> None:
    system = json.loads(path.read_text(encoding="utf-8"))
    tested = engine.KINDS[system["engine"]](system)
    words = read(LIST)

    def some(part: list[dict]) -> list[tuple[int, int]]:
        with contextlib.closing(engine.Process(tested, system["forms"]["HAN"], "macos")) as process:
            def best(word: dict, typed: str) -> int:
                accepted = {h.translate(scoring.FOLD) for h in word["han"].split("|")}
                return min((r for k in typed.split("|") if (r := rank(process.type("?" + k)["candidates"], accepted))), default=0)

            return [(best(w, w["keys"]), best(w, w["toned"])) for w in part]

    parts = [words[i::4] for i in range(4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        ranks = list(pool.map(some, parts))
    found = [ranks[i % 4][i // 4] for i in range(len(words))]
    write(OUT / f"{path.stem}.tsv", ["han", "keys", "toned", "rank", "rank_toned"], [(*w.values(), *r) for w, r in zip(words, found, strict=True)])
    about = {"name": system["name"], "version": tested.about["version"], "dictionary": size(system)}
    (OUT / f"{path.stem}.json").write_text(json.dumps(about, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(path.stem, about["dictionary"], *(Counter(min(r[i], 11) for r in found) for i in (0, 1)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("systems", nargs="*", type=Path)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.build:
        build()
    for system in args.systems:
        measure(system)
