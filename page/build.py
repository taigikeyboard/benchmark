"""results/ -> one static page, no script; every chart is HTML or SVG. uv run python page/build.py <output dir>"""

import csv
import json
import shutil
import sys
from html import escape
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "score"))
import score

REPO = "https://github.com/taigikeyboard/ime-benchmark"
FORMS = {"HAN": "Hanji", "HL": "Han-Lo", "TL": "Tâi-lô"}
SYSTEMS = {"taigikeyboard": "TaigiKeyboard", "taiwanesetaigi-no-word-mode": "MOE, word mode off", "taiwanesetaigi": "MOE, default"}
KEYS = {False: "No tones", True: "Tones"}
REGISTERS = {"chat": "Chat", "forum": "Forum", "service": "Service", "review": "Review", "subtitle": "Subtitle", "prose": "Prose", "verse": "Verse",
             "education": "School", "travel": "Travel", "tech": "Tech", "news": "News", "health": "Health"}
USES = (("memory_peak_mb", "Peak memory", "MB"), ("cpu_ms_per_key", "CPU per key", "ms"), ("key_ms_median", "Wait per key, median", "ms"),
        ("key_ms_p95", "Wait per key, 95th percentile", "ms"))
TICKS = (0, 25, 50, 75, 100)


def percent(x: float) -> str:
    return f"{x:.1%}"


def number(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}"


def load() -> tuple[list[dict], dict, dict]:
    """The sentences; {(system, form, toned): its run with scores}; {system: resources}."""
    rows = [json.loads(line) for line in (ROOT / "sets/c1/rows.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = {(g["form"], g["toned"]): g for g in json.loads((ROOT / "results/scores.json").read_text(encoding="utf-8")) if g["platform"] == "engine"}
    runs, uses = {}, {}
    for system in SYSTEMS:
        home = ROOT / "results/engine" / system
        uses[system] = json.loads((home / "resources.json").read_text(encoding="utf-8"))
        for meta_file in sorted(home.glob("*/meta.json")):
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            with (meta_file.parent / "out.tsv").open(encoding="utf-8", newline="") as f:
                outputs = {r["id"]: score.unescape(r["output"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
            form, toned, title = meta["form"], meta["toned"], f"{meta['name']} {meta['version']}"
            right = [score.score(r, outputs[r["id"]], form, toned=toned)["right"] for r in rows]
            found = groups[form, toned]["systems"][title]
            if sum(right) != found["right"]["right"]:
                raise SystemExit(f"{title} {form}: scores.json is of other outputs")
            runs[system, form, toned] = {"title": title, "outputs": outputs, "right": right, "pairs": groups[form, toned]["pairs"]} | {"score": found}
    return rows, runs, uses


def panel(title: str, unit: str, content: str, wide: bool = False) -> str:
    return f'<figure{" class=wide" if wide else ""}><figcaption><h2>{title}</h2><span>{unit}</span></figcaption><div class="panel">{content}</div></figure>'


def dots(runs: dict) -> str:
    """A dot for the share of whole sentences right, a line for its 95% interval."""
    out = []
    for form, title in FORMS.items():
        lines = []
        for system, name in SYSTEMS.items():
            if run := runs.get((system, form, False)):
                rate = run["score"]["right"]
                low, high = rate["wilson95"]
                tip = f"{name}: {rate['right']}/60, {percent(rate['share'])}, 95% CI {percent(low)}–{percent(high)}"
                lines.append(f'<div class="row {system}" title="{tip}"><span class="name">{name}</span><span class="plot">'
                             f'<i class="interval" style="left:{low:.2%};width:{high - low:.2%}"></i><i class="dot" style="left:{rate["share"]:.2%}"></i>'
                             f'</span><b>{percent(rate["share"])}</b></div>')
        out.append(f'<section class="multiple"><h3>{title}</h3>{"".join(lines)}</section>')
    axis = "".join(f'<i style="left:{t}%">{t}{"%" if t == 100 else ""}</i>' for t in TICKS)
    return f'<div class="dots">{"".join(out)}<div class="row axis" aria-hidden="true"><span></span><span class="plot">{axis}</span><b></b></div></div>'


def spread(values: list[float], gap: float) -> list[float]:
    """Label heights, moved apart where they would touch."""
    order = sorted(range(len(values)), key=values.__getitem__)
    placed = list(values)
    for before, now in pairwise(order):
        placed[now] = max(placed[now], placed[before] + gap)
    return placed


def slopes(runs: dict) -> str:
    """Without tones on the left, with tones on the right."""
    def y(share: float) -> float:
        return 190 - 170 * share

    out = []
    for form, title in FORMS.items():
        found = [(s, runs[s, form, False]["score"]["right"]["share"], runs[s, form, True]["score"]["right"]["share"])
                 for s in SYSTEMS if (s, form, True) in runs]
        left, right = (spread([y(f[side]) for f in found], 15) for side in (1, 2))
        lines = "".join(
            f'<g class="{s}"><title>{SYSTEMS[s]}: {percent(a)} → {percent(b)}</title><line x1="62" y1="{y(a):.1f}" x2="198" y2="{y(b):.1f}"/>'
            f'<circle cx="62" cy="{y(a):.1f}" r="5"/><circle cx="198" cy="{y(b):.1f}" r="5"/>'
            f'<text x="50" y="{at + 5:.1f}" text-anchor="end">{percent(a)}</text><text x="210" y="{to + 5:.1f}">{percent(b)}</text></g>'
            for (s, a, b), at, to in zip(found, left, right, strict=True))
        out.append(f'<section class="multiple"><h3>{title}</h3><svg viewBox="0 0 260 232" role="img" aria-label="{title}: sentences right without and with tones">'
                   f'<path class="grid" d="M62 20V190M198 20V190"/>{lines}'
                   f'<text class="tick" x="62" y="224" text-anchor="middle">{KEYS[False]}</text><text class="tick" x="198" y="224" text-anchor="middle">{KEYS[True]}</text></svg></section>')
    return f'<div class="slopes">{"".join(out)}</div>'


def squares(rows: list[dict], runs: dict) -> str:
    """One square per sentence, filled when the whole sentence is right."""
    kinds = list(dict.fromkeys(r["register"] for r in rows))
    out = []
    for system, name in SYSTEMS.items():
        right = dict(zip((r["id"] for r in rows), runs[system, "HAN", False]["right"], strict=True))
        cells = "".join('<span class="five">' + "".join(
            f'<i class="{"on" if right[r["id"]] else "off"}" title="{r["id"]}: {"right" if right[r["id"]] else "wrong"}"></i>'
            for r in rows if r["register"] == k) + "</span>" for k in kinds)
        out.append(f'<div class="squares {system}"><span class="name">{name}<b>{sum(right.values())}/{len(rows)}</b></span><div class="cells">{cells}</div></div>')
    labels = "".join(f"<span>{REGISTERS[k]}</span>" for k in kinds)
    return f'{"".join(out)}<div class="squares labels" aria-hidden="true"><span></span><div class="cells">{labels}</div></div>'


def bar_rows(values: dict, unit: str, top: float) -> str:
    return "".join(f'<div class="row {s}"><span class="name">{SYSTEMS[s]}</span><span class="plot"><i class="bar" style="width:{v / top:.2%}"></i></span>'
                   f'<b>{number(v)}<small> {unit}</small></b></div>' for s, v in values.items())


def bars(uses: dict) -> str:
    out = []
    for key, title, unit in USES:
        values = {s: u[key] for s, u in uses.items()}
        out.append(f'<section class="multiple"><h3>{title}</h3>{bar_rows(values, unit, max(values.values()))}</section>')
    return f'<div class="bars">{"".join(out)}</div>'


def errors(runs: dict) -> str:
    found = {form: {s: 100 * runs[s, form, False]["score"]["error_rate"] for s in SYSTEMS if (s, form, False) in runs} for form in FORMS}
    top = max(v for values in found.values() for v in values.values())
    return "".join(f'<section class="multiple"><h3>{FORMS[form]}</h3>{bar_rows(values, "%", top)}</section>' for form, values in found.items())


def duels(runs: dict) -> str:
    """Sentences that only one of the two got right: TaigiKeyboard to the left, the other to the right."""
    ours, out, found = "taigikeyboard", [], []
    for theirs in list(SYSTEMS)[1:]:
        for form, toned in [(f, t) for f in FORMS for t in KEYS if (theirs, f, t) in runs]:
            a, b = runs[ours, form, toned], runs[theirs, form, toned]
            pair = next(p for p in a["pairs"] if {p["a"], p["b"]} == {a["title"], b["title"]})
            wins = (pair["a_only"], pair["b_only"]) if pair["a"] == a["title"] else (pair["b_only"], pair["a_only"])
            found.append((theirs, form, toned, wins, pair["p_holm"]))
    most = max(max(f[3]) for f in found)
    for theirs in list(SYSTEMS)[1:]:
        lines = "".join(
            f'<div class="duel"><span class="name">{FORMS[form]}<small> {KEYS[toned].lower()}</small></span><b>{ours_only}</b>'
            f'<span class="plot left {ours}"><i class="bar" style="width:{ours_only / most:.2%}"></i></span>'
            f'<span class="plot {theirs}"><i class="bar" style="width:{theirs_only / most:.2%}"></i></span><b>{theirs_only}</b>'
            f'<span class="p{" sure" if p < 0.05 else ""}">p {"&lt; 0.001" if p < 0.001 else f"= {p:.2g}"}</span></div>'
            for system, form, toned, (ours_only, theirs_only), p in found if system == theirs)
        out.append(f'<section class="multiple"><h3>TaigiKeyboard : {SYSTEMS[theirs]}</h3>{lines}</section>')
    return "".join(out)


def page() -> str:
    rows, runs, uses = load()
    legend = "".join(f'<li class="{s}">{name}</li>' for s, name in SYSTEMS.items())
    charts = "".join((
        panel("Whole sentences right", "no tones, % of 60, 95% CI", dots(runs)),
        panel("Wrong characters or syllables", "no tones, %", errors(runs)),
        panel("Typing tones", "whole sentences right, %", slopes(runs), wide=True),
        panel("Sentence by sentence", "Hanji, no tones", squares(rows, runs)),
        panel("Head to head", "sentences only one got right", duels(runs)),
        panel("Memory and speed", "conversion engine only", bars(uses), wide=True)))
    versions = "".join(f"<li>{escape(v)}</li>" for v in (f"TaigiKeyboard {uses['taigikeyboard']['version']}", f"MOE TaiwaneseTaigi {uses['taiwanesetaigi']['version']}",
                                                         f"{uses['taigikeyboard']['os']}, Apple silicon", "Set c1, 60 sentences"))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>Taigi IME Benchmark</title>
<meta name="description" content="Taiwanese input methods compared: whole-sentence accuracy, memory and speed.">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><h1>Taigi IME Benchmark</h1><ul class="legend">{legend}</ul></header>
<main>{charts}</main>
<footer><ul>{versions}<li><a href="{REPO}/blob/main/docs/design.md">Method</a></li><li><a href="{REPO}/tree/main/results">Data</a></li></ul></footer>
</body>
</html>
"""


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(), encoding="utf-8")
    shutil.copy(ROOT / "page/style.css", out)


if __name__ == "__main__":
    main()
