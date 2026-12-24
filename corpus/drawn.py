"""Annotated sentences of publications -> the rows of a set: what was published is the standard answer.

  uv run python corpus/drawn.py sets/c2

Reads source.txt and drawn.tsv (corpus/draw.py) there and writes rows.jsonl. The words must add up to the published
text, letter for letter, or it stops. A flag asks a person to look; it never drops a sentence.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import kautian
import rows as c1
import tl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "score"))
import text

EACH = 60
# What 公視台語台 itself writes in two ways, by reading: 个 3,665 and 個 836 times; 佇 4,901, and 咧 in many of its 2,630.
BOTH = {"e5": {"个", "個"}, "ti7": {"佇", "咧"}}


def published(path: Path) -> dict[tuple[str, int], dict]:
    out, seen = {}, Counter()
    lines = path.read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        d = dict(zip(lines[0].split("\t"), line.split("\t"), strict=True))
        seen[d["form"]] += 1
        out[d["form"], seen[d["form"]]] = d
    return out


def passed_over(source: str) -> set[tuple[str, int]]:
    return {(form, int(n)) for form, numbers in re.findall(r"^#- (HAN|HL|TL) ((?:\d+ )+)", source, re.MULTILINE) for n in numbers.split()}


def romanized_words(d: dict) -> list[tuple[str, str]]:
    """TL: each printed word with its syllables' Hanji from the sentence beside it."""
    han = [u.value for u in text.units(d["hanji"])]
    out = []
    for word in re.findall(r"(?:--)?[^\s-]+(?:-[^\s-]+)*", d["text"]):
        n = len(tl.syllables(word))
        out.append(("".join(han[:n]), word))
        han = han[n:]
    if han:
        raise SystemExit(f"{d['text']}: more Hanji than syllables")
    return out


def written(d: dict, words: list[tuple[str, str]]) -> list[list[str]]:
    """The published text cut at the words, each as units: a Hanji or a syllable key."""
    units, out = text.units(d["text"]), []
    for han, reading in words:
        keys, part = [k.lstrip("-") for k in tl.syllables(reading)], units[:len(tl.syllables(reading))]
        units = units[len(part):]
        if len(han) != len(keys) or len(part) != len(keys):
            raise SystemExit(f"{d['text']}: {han}/{reading} does not fit")
        for unit, h, key in zip(part, han.translate(text.FOLD), keys, strict=True):
            if unit.value != (h if unit.kind == "han" else key):
                raise SystemExit(f"{d['text']}: {han}/{reading} is not {unit.value}")
        out.append([u.value for u in part])
    if units:
        raise SystemExit(f"{d['text']}: the words end before it")
    return out


def word(han: str, reading: str, as_written: list[str], form: str, scripts: c1.Scripts) -> dict:
    key = tl.key(reading)
    kind, prefer = scripts.of(han, key)
    hans, keys = kautian.accepted(han, key)
    hans += [better for better, others in kautian.variants().items() if han in others and (better, key) in kautian.pairs()]
    if form == "HAN":
        hans += sorted(BOTH.get(key.lstrip("-"), set()) - {han}) if han in BOTH.get(key.lstrip("-"), ()) else []
    lo, hanji = any(u.isascii() for u in as_written), not all(u.isascii() for u in as_written)
    out = {"han": han, "tl": reading, "script": kind, "prefer": prefer if kind == "either" else kind,
           "hans": list(dict.fromkeys(hans)), "keys": keys}
    if form == "HL":
        out["prefer"] = "lo" if lo else "han"
        if kind != out["prefer"]:  # the author's own way is never the wrong script
            out["script"] = "either"
        if lo and hanji:
            out["mixed"] = as_written
    return out


def build(folder: Path) -> list[dict]:
    drawn, source, scripts = published(folder / "drawn.tsv"), (folder / "source.txt").read_text(encoding="utf-8"), c1.Scripts()
    out, used, skipped = [], {}, passed_over(source)
    for line in source.splitlines():
        if not line or line.startswith("#"):
            continue
        form, n, words, *alts = (f.strip() for f in line.split("|"))
        d = drawn[form, int(n)]
        pairs = [tuple(w.split("/")) for w in words.split()] or romanized_words(d)
        used.setdefault(form, []).append(int(n))
        row = {"id": f"{form.lower()}-{len(used[form])}", "form": form, "register": d["source"].split(":")[0], "route": "real",
               "seed": d["source"], "date": d["date"],
               "words": [word(h, r, w, form, scripts) for (h, r), w in zip(pairs, written(d, pairs), strict=True)],
               "alts": [c1.parse_words(a, scripts) for a in alts]}
        row["flags"], row["forms"] = c1.check(row), {form: d["text"]}
        out.append(row)
    for form, numbers in used.items():
        gone = {n for f, n in skipped if f == form}
        unclear = (set(numbers) | gone) ^ set(range(1, numbers[-1] + 1)) | set(numbers) & gone
        if len(numbers) != EACH or unclear:
            raise SystemExit(f"{form}: {len(numbers)} sentences; neither used nor passed over, or both: {sorted(unclear)}")
    return out


def main() -> None:
    folder = Path(sys.argv[1])
    found = build(folder)
    (folder / "rows.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found), encoding="utf-8")
    print(f"{len(found)} sentences, {sum(len(r['words']) for r in found)} words")
    for r in found:
        for f in r["flags"]:
            print(f"{r['id']}\t{f}")


if __name__ == "__main__":
    main()
