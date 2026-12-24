"""Raw outputs -> scores. Every number comes from the published files alone.

  uv run python score/score.py results/<set> [--set sets/<set>] [--judged judged.jsonl] [--sheet sheet.jsonl]

results/<set> is searched for run folders (runner/run.py): meta.json, out.tsv, manifest.sha256. Runs are compared
only within one platform, form, tone condition and way of confirming. Writes scores.json and scores.md there.

--sheet writes the distinct wrong outputs, shuffled and without system names, for grading A (same words, other
spelling), B (other words, fluent) or C (wrong); --judged reads the grades back.
"""

import argparse
import csv
import hashlib
import json
import math
import random
import re
import sys
import unicodedata
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text

ROOT = Path(__file__).resolve().parents[1]
SEED, RESAMPLES = 20261224, 10000
LENGTHS = ((4, 8), (9, 16), (17, 40))
AUTHORS = "96.5%"  # script_table.py: held-out clauses of BONG Pò authors that keep the rule themselves


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar(b: int, c: int) -> float:
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def holm(values: list[float]) -> list[float]:
    out, running = [0.0] * len(values), 0.0
    for rank, i in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        running = max(running, min(1.0, (len(values) - rank) * values[i]))
        out[i] = running
    return out


def bootstrap(differences: list[int]) -> tuple[float, float]:
    """95% percentile interval of the mean, resampling sentences."""
    rng, n = random.Random(SEED), len(differences)
    means = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(RESAMPLES))
    return means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]


def plain(s: str) -> str:
    return unicodedata.normalize("NFC", s.strip()).casefold()


def score(row: dict, output: str, form: str, *, toned: bool, judged: dict | None = None) -> dict:
    """One sentence. `right`: the standard answer; for HL, the right words in either script, and `script` the
    right words in an allowed one."""
    found = text.units(output)
    seen = text.comparable(found, form)
    ways = text.options(row["words"], form, toned=toned)
    errors = text.distance(ways, seen)
    others = [text.distance(text.options(alt, form, toned=toned), seen) for alt in row["alts"]]
    grade = (judged or {}).get((form, row["id"], plain(output)))
    out = {"right": errors == 0, "errors": errors, "units": sum(len(w["han"]) for w in row["words"]),
           "also": errors == 0 or 0 in others or grade in ("A", "B"),
           "strict": plain(output) == plain(row["forms"][form]),
           "joined": any(u.kind == "bad" and len(text.cuts(u.value)) > 1 for u in found),
           "outside": any(w.get("src", "kautian") != "kautian" for w in row["words"])}
    if form == "HL":
        in_script = text.distance(text.options(row["words"], form, toned=toned, scripts=True), seen)
        out["script"], out["script_errors"] = in_script == 0, in_script - errors
    if form == "TL":
        out["letters"] = text.distance(text.toneless(ways), [text.letters(s) for s in seen])
        reference = text.units(row["forms"]["TL"])
        gaps = [a.gap == b.gap for a, b in zip(reference[1:], found[1:], strict=False)] if errors == 0 else []
        out["gaps"], out["gaps_right"] = len(gaps), sum(gaps)
    return out


def of_form(rows: list[dict], form: str) -> list[dict]:
    """In c1 every sentence is typed in every form; from c2 on each form has its own."""
    return [r for r in rows if r.get("form", form) == form]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unescape(cell: str) -> str:
    """runner/run.py's `tsv` undone."""
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": "\r"}.get(m[1], m[1]), cell)


def name_of(system: str, recorded: str) -> str:
    """The name in the system file as it is today; a run keeps the one it was recorded with."""
    path = ROOT / "systems" / f"{system}.json"
    return json.loads(path.read_text(encoding="utf-8"))["name"] if path.exists() else recorded


def load(folder: Path, rows: list[dict], set_digest: str) -> dict:
    """One run, refused unless its files are as the runner left them and it typed this very set."""
    for line in (folder / "manifest.sha256").read_text(encoding="utf-8").splitlines():
        want, name = line.split("  ", 1)
        if digest(folder / name) != want:
            raise SystemExit(f"{folder / name}: changed since the run")
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    if meta["set_sha256"] != set_digest:
        raise SystemExit(f"{folder}: ran on another version of the set")
    with (folder / "out.tsv").open(encoding="utf-8", newline="") as f:
        outputs = {r["id"]: unescape(r["output"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    if list(outputs) != [r["id"] for r in of_form(rows, meta["form"])]:
        raise SystemExit(f"{folder}: sentences missing or out of order")
    return meta | {"name": name_of(folder.parent.name, meta["name"]), "outputs": outputs}


def percent(x: float) -> str:
    return f"{x:.1%}"


def summary(rows: list[dict], scores: list[dict], form: str) -> dict:
    n = len(rows)

    def rate(name: str) -> dict:
        k = sum(s[name] for s in scores)
        return {"right": k, "share": k / n, "wilson95": wilson(k, n)}

    registers = sorted({r["register"] for r in rows})
    out = {name: rate(name) for name in ("right", "also", "strict", *(["script"] if form == "HL" else []))}
    out["by_register_mean"] = sum(
        sum(s["right"] for r, s in zip(rows, scores, strict=True) if r["register"] == g) / sum(r["register"] == g for r in rows)
        for g in registers) / len(registers)
    total = sum(s["units"] for s in scores)
    out["error_rate"] = sum(s["errors"] for s in scores) / total
    out["joined"] = sum(s["joined"] for s in scores)  # romanized words without a gap, wrong because several cuts exist
    if form == "HL":
        out["script_error_rate"] = sum(s["script_errors"] for s in scores) / total
    if form == "TL":
        out["letter_error_rate"] = sum(s["letters"] for s in scores) / total
        out["tone_error_rate"] = out["error_rate"] - out["letter_error_rate"]
        gaps = sum(s["gaps"] for s in scores)
        out["hyphenation"] = sum(s["gaps_right"] for s in scores) / gaps if gaps else None

    def share(chosen: list[dict]) -> dict:
        return {"rows": len(chosen), "right": sum(s["right"] for s in chosen)}

    out["lengths"] = {f"{lo}–{hi}": share([s for s in scores if lo <= s["units"] <= hi]) for lo, hi in LENGTHS}
    out["words"] = {name: share([s for s in scores if s["outside"] == outside]) for name, outside in (("all in the MOE dictionary", False), ("some outside it", True))}
    out["routes"] = {g: share([s for r, s in zip(rows, scores, strict=True) if r["route"] == g]) for g in dict.fromkeys(r["route"] for r in rows)}
    return out


def separated(form: str, toned: bool, names: set[str]) -> list[str]:
    """Who had something typed between the syllables, which the others had not."""
    out = []
    for path in sorted((ROOT / "systems").glob("*.json")):
        system = json.loads(path.read_text(encoding="utf-8"))
        typed = system.get("separators", {}).get(form + ("-toned" if toned else ""))
        if typed and system["name"] in names:
            out.append(f"{system['name']} had `{typed}` typed between syllables, unlike the others; the keys are nearly the answer, so this says nothing about conversion.\n")
    return out


def table(group: dict, form: str) -> list[str]:
    def cell(x: dict) -> str:
        return f"{percent(x['share'])} ({percent(x['wilson95'][0])}–{percent(x['wilson95'][1])})"

    head = ["Input method", *(["Words right", f"Words and script right (authors: {AUTHORS})"] if form == "HL" else ["Standard"]), "Standard and other right answers", "Strict", "Wrong words" if form == "HL" else "Error rate"]
    head += {"TL": ["Wrong letters", "Wrong tones", "Hyphenation"], "HL": ["Right word, wrong script"]}.get(form, [])
    head += ["Sentences with syllables run together"] if form != "HAN" else []
    lines = ["| " + " | ".join(head) + " |", "|---" * len(head) + "|"]
    for name, s in sorted(group["systems"].items(), key=lambda x: -x[1]["right"]["right"]):
        cells = [name, cell(s["right"]), *([cell(s["script"])] if form == "HL" else []), percent(s["also"]["share"]),
                 percent(s["strict"]["share"]), percent(s["error_rate"])]
        if form == "TL":
            cells += [percent(s["letter_error_rate"]), percent(s["tone_error_rate"]),
                      "–" if s["hyphenation"] is None else percent(s["hyphenation"])]
        cells += [percent(s["script_error_rate"])] if form == "HL" else []
        cells += [str(s["joined"])] if form != "HAN" else []
        lines.append("| " + " | ".join(cells) + " |")
    for p in group["pairs"]:
        verdict = f"p = {p['p_holm']:.3g}" if p["p_holm"] < 0.05 else "no significant difference"
        lines.append(f"\n{p['a']} against {p['b']}: {p['a_only']} sentences right only in the former, {p['b_only']} only in the latter, "
                     f"difference {p['difference']:+.1%} ({p['ci95'][0]:+.1%} to {p['ci95'][1]:+.1%}), {verdict}")
    return lines


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("results", type=Path)
    p.add_argument("--set", type=Path, help="default: the one the folder is named after")
    p.add_argument("--judged", type=Path)
    p.add_argument("--sheet", type=Path)
    a = p.parse_args()
    a.set = a.set or ROOT / "sets" / a.results.resolve().name
    source = a.set / "rows.jsonl"
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    judged = {(d["form"], d["id"], plain(d["output"])): d["grade"]
              for d in map(json.loads, a.judged.read_text(encoding="utf-8").splitlines())} if a.judged else {}
    runs = [load(f.parent, rows, digest(source)) for f in sorted(a.results.rglob("meta.json"))]
    runs = [r for r in runs if not r["control"]]
    if not runs:
        raise SystemExit(f"no runs in {a.results}")
    groups: dict[tuple, dict] = {}
    wrong = set()
    for run in runs:
        typed = of_form(rows, run["form"])
        scores = [score(r, run["outputs"][r["id"]], run["form"], toned=run["toned"], judged=judged) for r in typed]
        group = groups.setdefault((run["platform"], run["form"], run["toned"], run["confirm_by"]), {"systems": {}, "right": {}})
        name = f"{run['name']} {run['version']}"
        if name in group["systems"]:
            raise SystemExit(f"two runs of {name} for the same table")
        group["systems"][name] = summary(typed, scores, run["form"])
        group["right"][name] = [s["right"] for s in scores]
        wrong |= {(run["form"], r["id"], r["forms"][run["form"]], run["outputs"][r["id"]])
                  for r, s in zip(typed, scores, strict=True) if not s["also"]}
    if a.sheet:
        listed = sorted(wrong)
        random.Random(SEED).shuffle(listed)
        a.sheet.write_text("".join(json.dumps(dict(zip(("form", "id", "reference", "output"), w, strict=True)) | {"grade": ""},
                                              ensure_ascii=False) + "\n" for w in listed), encoding="utf-8")
    per_form = " per form" if "form" in rows[0] else ""
    lines = [f"# Results\n\nSet `{a.set.name}`, {len(of_form(rows, 'HAN'))} sentences{per_form}, SHA-256 of `rows.jsonl` `{digest(source)}`. In brackets: 95% intervals.\n"]
    result = []
    for (platform, form, toned, confirm_by), group in sorted(groups.items()):
        right = group.pop("right")
        group["pairs"] = []
        for x, y in combinations(right, 2):
            differences = [i - j for i, j in zip(right[x], right[y], strict=True)]
            b, c = differences.count(1), differences.count(-1)
            group["pairs"].append({"a": x, "b": y, "a_only": b, "b_only": c, "difference": (b - c) / len(differences),
                                   "ci95": bootstrap(differences), "p": mcnemar(b, c)})
        for pair, adjusted in zip(group["pairs"], holm([q["p"] for q in group["pairs"]]), strict=True):
            pair["p_holm"] = adjusted
        lines += [f"## {platform}, {form}, {'with' if toned else 'without'} tones, {'whole sentences' if confirm_by == 'sentence' else 'word by word'}\n",
                  *separated(form, toned, {run["name"] for run in runs}), *table(group, form), ""]
        result.append({"platform": platform, "form": form, "toned": toned, "confirm_by": confirm_by} | group)
    (a.results / "scores.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (a.results / "scores.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
