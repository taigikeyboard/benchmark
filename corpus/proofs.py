"""Two proofreaders' files -> what the person sees, and how far the two agree.

  uv run python corpus/proofs.py <rows.jsonl>... --order order.json --a a.jsonl --b b.jsonl --out review-items.json

Rows whose seed starts with `control:` carry a planted error. The proofreaders' findings on them are counted,
not shown, so the person's own eye is what the planted errors measure.
"""

import argparse
import json
from difflib import SequenceMatcher
from pathlib import Path


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def text(words: list[dict]) -> str:
    return " ".join(f"{w['han']}/{w['tl']}" for w in words)


def changed(old: str, new: str) -> list[str]:
    a, b = old.split(), new.split()
    return [f"{' '.join(a[i:j]) or '(nothing)'} → {' '.join(b[k:m]) or '(deleted)'}"
            for tag, i, j, k, m in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("rows", type=Path, nargs="+")
    for name in ("order", "a", "b", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    a = p.parse_args()
    rows = {r["id"]: r for path in a.rows for r in read(path)}
    order = json.loads(a.order.read_text(encoding="utf-8"))
    proofs = {by: {d["n"]: d for d in read(path)} for by, path in (("A", a.a), ("B", a.b))}
    for by, found in proofs.items():
        if set(found) != set(range(1, len(order) + 1)):
            raise SystemExit(f"proofreader {by}: sentence numbers do not match")
    items, same, both = [], 0, {"A": 0, "B": 0, "either": 0, "both": 0}
    caught = {"A": [], "B": []}
    for n, name in enumerate(order, 1):
        row, proposals, results = rows[name], [], []
        control = row["seed"].startswith("control:")
        old = text(row["words"])
        for by in "AB":
            d = proofs[by][n]
            new = " ".join((d.get("words") or "").split())
            diff = changed(old, new) if new and new != old else []
            results.append(new if diff else old)
            hit = bool(diff) or d["verdict"] != "ok"
            if control and hit:
                caught[by].append(f"{name}: {'; '.join(diff)} {d['note']}")
            if not control:
                both[by] += hit
            if hit:
                proposals.append({"by": by, "words": new if diff else "", "changed": diff, "note": d["note"]})
        if not control:
            same += results[0] == results[1]
            both["either"] += bool(proposals)
            both["both"] += len(proposals) == 2
        alts = list(dict.fromkeys(x for by in "AB" for x in proofs[by][n].get("alts") or []))
        items.append({"n": n, "id": name, "control": control, "zh": row["zh"], "words": row["words"],
                      "flags": [] if control else row["flags"], "proposals": [] if control else proposals,
                      "alts": [] if control else alts})
    a.out.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(not i["control"] for i in items)
    print(f"{n} sentences: changed by A {both['A']}, by B {both['B']}, by either {both['either']}, by both {both['both']}; "
          f"same resulting sentence {same}")
    for by, found in caught.items():
        print(f"planted errors {by} reported: {len(found)}/{len(items) - n}", *found, sep="\n  ")


if __name__ == "__main__":
    main()
