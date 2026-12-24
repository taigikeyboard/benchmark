"""Real sentences for a set, drawn from taigi-corpus: what was published is the standard answer.

  uv run python corpus/draw.py sets/c2/drawn.tsv

HAN: Taiwanese news of 公視台語台. HL: 台文通訊BONG報. TL: texts printed in romanization, beside their Hanji.
One clause for each article, in an order fixed by SEED. More are drawn than the set needs: a person reads
them from the top, and writes down why one is passed over (ANNOTATION.md).
"""

import json
import random
import re
import sys
from pathlib import Path

import script_table
import tl

CORPUS = Path(__file__).resolve().parents[2] / "taigi-corpus"
NEWS = CORPUS / "sources/taigitv_news/raw/articles.jsonl"
NORMALIZED = CORPUS / "data/normalized"
SEED, DRAWN = 20261224, 110
SHORTEST, LONGEST = 5, 20  # syllables
NEWS_SINCE, BONG_SINCE = "2026-07", "2015"
RUNNING = 10  # clauses of an article that is more than a table of contents
ROMANIZED = ("sinpak_900leku", "kok4hau7")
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


def marked(text: str) -> str:
    """Digit tones to marks: `tshu3-tsing5` -> `tshù-tsîng`."""
    marks = {digit: mark for mark, digit in tl.TONES.items() if mark != "\u0306"}

    def one(m: re.Match) -> str:
        letters, tone = m[1], m[2]
        if tone in "14":
            return letters
        at = next((i for v in ("a", "oo", "e", "o", "i", "u", "ng", "m") if (i := letters.lower().find(v)) >= 0), 0)
        if re.search(r"iu|ui", letters.lower()) and "a" not in letters.lower():
            at = max(letters.lower().find("i"), letters.lower().find("u"))
        return letters[:at + 1] + marks[tone] + letters[at + 1:]

    return re.sub(r"([A-Za-z]+)([1-9])", one, text)


def romanized():
    for source in ROMANIZED:
        for d in documents(source):
            text, reading = d["text"], marked(d["metadata"].get("parallel_poj") or "")
            han, lo = clauses(text), clauses(reading)
            if len(han) == len(lo):
                yield d["id"], d["metadata"].get("publication_date") or "", [
                    (b, a) for a, b in zip(han, lo, strict=True) if fits(b, "TL") and fits(a, "HAN") and size(a) == size(b)]


def main() -> None:
    rng, out = random.Random(SEED), ["form\tsource\tdate\ttext\thanji"]
    for form, found in (("HAN", news()), ("HL", bong()), ("TL", romanized())):
        choices = sorted((i, date, c) for i, date, c in found if c)
        groups = [choices] if form != "TL" else [[c for c in choices if c[0].startswith(s)] for s in ROMANIZED]
        picked = [rng.sample(g, min(DRAWN // len(groups), len(g))) for g in groups]
        for i, date, c in (x for turn in zip(*picked, strict=False) for x in turn):
            out.append("\t".join((form, i, date, *rng.choice(c))))
        print(form, [len(g) for g in groups], "articles")
    Path(sys.argv[1]).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
