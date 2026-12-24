"""Real sentences for a set, drawn from taigi-corpus: what was published is the standard answer.

  uv run python corpus/draw.py sets/c2/drawn.tsv

HAN: news of Taigi TV. HL: BONG Pò. TL: articles of Iûnn Ún-giân's corpus printed
in Pe̍h-ōe-jī, rewritten as TL.
One clause for each article, in an order fixed by SEED. More are drawn than the set needs: a person reads
them from the top, and writes down why one is passed over (ANNOTATION.md).
"""

import json
import random
import re
import sys
from pathlib import Path

import kautian
import script_table
import tl

CORPUS = Path(__file__).resolve().parents[2] / "taigi-corpus"
NEWS = CORPUS / "sources/taigitv_news/raw/articles.jsonl"
NORMALIZED = CORPUS / "data/normalized"
SEED, DRAWN = 20261224, 110
SHORTEST, LONGEST = 5, 20  # syllables
NEWS_SINCE, BONG_SINCE, POJ_SINCE = "2026-07", "2015", "2000"
RUNNING = 10  # clauses of an article that is more than a table of contents
# The romanized texts whose words TaigiKeyboard counted (its dictionary/docs/SOURCES.md): no sentence may share OVERLAP syllables with them.
COUNTED = ("icorpus_hanji", "sinpak_900leku", "kok4hau7", "taigi_bible_nt", "kipsupin_2009", "nmtl_dadwt", "khinhoan_pojbh")
OVERLAP = 5
POJ_WORD = re.compile(r"(?:--)?[A-Za-z]+\d?(?:--?[A-Za-z]+\d?)*")
STOP = re.compile(r"[^\w\s\-\u00b7\u0300-\u036f\u0358\u207f]|[\n_]")
HAN = re.compile(script_table.HAN)


def documents(source: str):
    for line in (NORMALIZED / f"{source}.jsonl").open(encoding="utf-8"):
        yield json.loads(line)


def clauses(text: str) -> list[str]:
    return [c.strip() for c in STOP.split(text) if c.strip()]


def size(clause: str) -> int:
    return len(HAN.findall(clause)) + sum(len(tl.syllables(w)) for w in tl.WORD.findall(clause))


def fits(clause: str, form: str) -> bool:
    han, lo = bool(HAN.search(clause)), bool(tl.WORD.search(clause))
    return SHORTEST <= size(clause) <= LONGEST and not re.search(r"\d", clause) and (han, lo) == {"HAN": (True, False), "HL": (True, True), "TL": (False, True)}[form]


def news():
    for line in NEWS.open(encoding="utf-8"):
        d = json.loads(line)
        if d.get("text") and d["date"] >= NEWS_SINCE:
            yield f"taigitv_news:{d['id']}", d["date"], [(c, "") for c in clauses(d["text"]) if fits(c, "HAN")]


def bong():
    mixed = dict(script_table.articles())
    for d in documents("tsbp"):
        date = d["metadata"].get("publication_date") or ""
        if d["id"] in mixed and date >= BONG_SINCE:
            found = [(c, "") for c in clauses(mixed[d["id"]].split("\n", 1)[-1]) if fits(c, "HL")]
            yield d["id"], date, found if len(found) >= RUNNING else []


def key(syllable: str) -> str:
    """`chiaN5`, digit tone and capital N for the nasal, or a syllable with marks -> `tsiann5`."""
    m = re.fullmatch(r"(.*?)(\d?)", re.sub("(?<=[a-z])N", "nn", syllable))
    plain = tl.syllable(m[1])
    return plain[:-1] + m[2] if m[2] else plain


def marked(syllable: str) -> str:
    """`tshiu7` -> `tshiū`."""
    letters, tone = syllable[:-1], syllable[-1]
    if tone in "14":
        return letters
    at = next(i for v in ("a", "oo", "e", "o", "i", "u", "ng", "m") if (i := letters.find(v)) >= 0)
    if "iu" in letters or letters.startswith("ui") or re.search("[^aeio]ui", letters):
        at = max(letters.find("i"), letters.find("u"))
    mark = next(m for m, digit in tl.TONES.items() if digit == tone)
    return letters[:at + 1] + mark + letters[at + 1:]


def keys_of(text: str) -> list[str]:
    return [key(s) for s in re.findall(rf"{tl.LETTER}+\d?", text)]


def counted() -> set[tuple[str, ...]]:
    """Every stretch of OVERLAP syllables in the texts TaigiKeyboard counted."""
    texts = [d["metadata"].get("parallel_poj") or "" for source in COUNTED for d in documents(source)]
    texts += [str(cell) for row in kautian.sheets()["例句"] for cell in row]
    out = set()
    for syllables in map(keys_of, texts):
        out.update(zip(*(syllables[i:] for i in range(OVERLAP)), strict=False))
    return out


def romanized():
    known, legal = counted(), kautian.inventory()
    for d in documents("ungian_guliau_supin"):
        date = d["metadata"].get("publication_date") or ""
        if ":POJ:" not in d["id"] or date < POJ_SINCE:
            continue
        found = []
        for printed in clauses(d["text"]):
            words = printed.split()
            syllables = keys_of(printed)
            if (SHORTEST <= len(syllables) <= LONGEST and all(POJ_WORD.fullmatch(w) for w in words) and all(s[:-1] in legal for s in syllables)
                    and not known & set(zip(*(syllables[i:] for i in range(OVERLAP)), strict=False))):
                found.append((" ".join(re.sub(r"[A-Za-z]+\d?", lambda m: marked(key(m[0])), w) for w in words), printed))
        yield d["id"], date, found


def main() -> None:
    rng, out = random.Random(SEED), ["form\tsource\tdate\ttext\tprinted"]
    for form, found in (("HAN", news()), ("HL", bong()), ("TL", romanized())):
        choices = sorted((i, date, c) for i, date, c in found if c)
        for i, date, c in rng.sample(choices, min(DRAWN, len(choices))):
            out.append("\t".join((form, i, date, *rng.choice(c))))
        print(form, len(choices), "articles")
    Path(sys.argv[1]).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
