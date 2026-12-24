"""results/ -> one static page, no script; every chart is HTML or SVG. uv run python page/build.py <output dir>"""

import csv
import json
import shutil
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "score"))
import score

REPO = "https://github.com/taigikeyboard/benchmark"
SET, WORDS = "c2", "w1"
FORMS = {"HAN": "全漢", "HL": "漢羅濫", "TL": "全羅"}
SYSTEMS = {"taigikeyboard": "台語齒盤", "taiwanesetaigi-no-word-mode": "教育部臺灣台語輸入法（單詞模式關）",
           "taiwanesetaigi": "教育部臺灣台語輸入法（單詞模式開）", "taigihakka": "信望愛台語客語輸入法"}
KEYS = {False: "無拍聲調", True: "有拍聲調"}
WAYS = {False: "規句拍", True: "字一个一个拍"}
SOURCES = {"taigitv_news": "公視台語台新聞", "tsbp": "台文通訊BONG報", "ungian_guliau_supin": "楊允言台語文語料庫"}
# With tones the keys of romanized text are nearly the answer, so that condition measures nothing (docs/design.md 6.2).
CONDITIONS = [(form, toned) for form in FORMS for toned in KEYS if (form, toned) != ("TL", True)]
RIGHT = "規句正確率"
SYLLABLES = {"1": "一音節", "2": "兩音節", "3": "三音節", "4+": "四音節以上"}
TOPS = (1, 5, 10)
# What, unit, and its scale: where it ends, a line every, a number every.
USES = (("start_ms", "啟動到拍出第一个詞", "毫秒", (150, 25, 50)), ("cpu_ms_per_key", "拍一齒 ê CPU 時間", "毫秒", (50, 5, 10)),
        ("memory_peak_mb", "記憶體上懸用量", "MB", (35, 5, 5)))
WAITS = {"p50": "中位數", "p95": "第 95 百分位", "p99": "第 99 百分位", "worst": "上慢"}


def percent(x: float) -> str:
    return f"{x:.1%}"


def number(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}"


def load() -> tuple[list[dict], dict, dict]:
    """The sentences; {(system, form, toned, by word): its run with scores}; {system: performance}."""
    rows = [json.loads(line) for line in (ROOT / "sets" / SET / "rows.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = {(g["form"], g["toned"], g["confirm_by"] == "word"): g for g in json.loads((ROOT / "results" / SET / "scores.json").read_text(encoding="utf-8")) if g["platform"] == "engine"}
    runs, uses = {}, {}
    for system in SYSTEMS:
        home = ROOT / "results" / SET / "engine" / system
        uses[system] = json.loads((home / "performance.json").read_text(encoding="utf-8"))
        for meta_file in sorted(home.glob("*/meta.json")):
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            with (meta_file.parent / "out.tsv").open(encoding="utf-8", newline="") as f:
                outputs = {r["id"]: score.unescape(r["output"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
            form, toned, by_word, title = meta["form"], meta["toned"], meta["confirm_by"] == "word", f"{score.name_of(system, meta['name'])} {meta['version']}"
            if (form, toned) not in CONDITIONS:
                continue
            scores = {r["id"]: score.score(r, outputs[r["id"]], form, toned=toned) for r in score.of_form(rows, form)}
            group = groups[form, toned, by_word]
            found = group["systems"][title]
            if sum(s["right"] for s in scores.values()) != found["right"]["right"]:
                raise SystemExit(f"{title} {form}: scores.json is of other outputs")
            runs[system, form, toned, by_word] = {"title": title, "outputs": outputs, "scores": scores, "score": found}
    return rows, runs, uses


def tip(title: str, head: list[str], lines: dict[str, list[str]]) -> str:
    """The numbers behind a part of a chart, shown while the pointer or the keyboard is on it."""
    heads = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "".join(f'<tr class="{s}"><th scope="row">{SYSTEMS.get(s, s)}</th>{"".join(f"<td>{c}</td>" for c in cells)}</tr>' for s, cells in lines.items())
    return f'<div class="tip" role="tooltip"><table><caption>{title}</caption><thead><tr><td></td>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def panel(title: str, unit: str, content: str, wide: bool = False, folded: bool = False, keyed: bool = True) -> str:
    """A rule and title, the unit beside it, then the key, unless the chart names its own lines."""
    key = "".join(f'<li class="{s}">{name}</li>' for s, name in SYSTEMS.items())
    if folded:
        return f'<details class="wide"><summary><h2>{title}</h2></summary><ul class="key">{key}</ul>{content}</details>'
    return (f'<figure{" class=wide" if wide else ""}><figcaption><h2>{title}</h2>{f"<p>{unit}</p>" if unit else ""}</figcaption>'
            f'{f"""<ul class="key">{key}</ul>""" if keyed else ""}{content}</figure>')


def grouped(groups: list[tuple[str, dict, dict, str]], scale: tuple[int, int, int], unit: str = "") -> str:
    """Bars side by side under an axis at the top, `unit` at its end. A group: its name, its values, their intervals, its tip."""
    top, step, numbered = scale
    if (most := max([*(v for _, values, _, _ in groups for v in values.values()), *(i[1] for _, _, found, _ in groups for i in found.values())])) > top:
        raise SystemExit(f"{most:.1f} is beyond the end of its axis, {top}")
    axis = "".join(f'<i style="left:{100 * t / top:.2f}%">{t}{unit if t == top else ""}</i>' for t in range(0, top + 1, numbered))
    out = []
    for name, values, intervals, detail in groups:
        lines = "".join(
            f'<div class="{s}"><i class="bar" style="width:{100 * v / top:.2f}%"></i>'
            + (f'<i class="interval" style="left:{100 * intervals[s][0] / top:.2f}%;width:{100 * (intervals[s][1] - intervals[s][0]) / top:.2f}%"></i>' if s in intervals else "")
            + "</div>" for s, v in values.items())
        out.append(f'<div class="group" tabindex="0"><span class="name">{name}</span><div class="plot" style="--step:{100 * step / top:.4f}%">{lines}</div>{detail}</div>')
    return f'<div class="grouped"><div class="axis" aria-hidden="true"><span></span><div>{axis}</div></div>{"".join(out)}</div>'


def rights(runs: dict, conditions: list[tuple[str, bool]], scale: tuple[int, int, int], *, by_word: bool) -> str:
    """Whole sentences right; `conditions`: form and whether tones are typed."""
    groups = []
    for form, toned in conditions:
        found = {s: runs[s, form, toned, by_word]["score"]["right"] for s in SYSTEMS if (s, form, toned, by_word) in runs}
        detail = tip(f"{FORMS[form]}・{KEYS[toned]}", ["拍正確", "比例", "95% 區間"],
                     {s: [f"{r['right']}/{len(runs[s, form, toned, by_word]['scores'])}", percent(r["share"]), "–".join(percent(x) for x in r["wilson95"])] for s, r in found.items()})
        name = FORMS[form] + (f"<small>{KEYS[toned]}</small>" if by_word else "")
        groups.append((name, {s: 100 * r["share"] for s, r in found.items()}, {s: [100 * x for x in r["wilson95"]] for s, r in found.items()}, detail))
    return grouped(groups, scale, "%")


def characters(runs: dict, toned: bool) -> str:
    """Characters right: what the error rate leaves. Extra characters are errors too, so it could fall below zero."""
    groups = []
    for form in (f for f, t in CONDITIONS if t == toned):
        title = FORMS[form]
        found = {s: 100 - 100 * runs[s, form, toned, False]["score"]["error_rate"] for s in SYSTEMS if (s, form, toned, False) in runs}
        if min(found.values()) < 0:
            raise SystemExit(f"{title}: more errors than characters, which this chart cannot show")
        groups.append((title, found, {}, tip(f"{title}・{KEYS[toned]}", ["字正確率"], {s: [f"{v:.1f}%"] for s, v in found.items()})))
    return grouped(groups, (100, 10, 10), "%")


def whole(runs: dict, toned: bool) -> str:
    """Whole sentences typed at once: sentences right on the left, characters right on the right."""
    return panel(KEYS[toned] + WAYS[False], "", '<div class="parts halves">'
                 f'<section class="part"><h3>{RIGHT} <small lang="en">Sentence accuracy</small></h3>{rights(runs, [c for c in CONDITIONS if c[1] == toned], (100, 10, 10), by_word=False)}</section>'
                 f'<section class="part"><h3>字正確率 <small lang="en">Character accuracy</small></h3>{characters(runs, toned)}</section></div>', wide=True)


def matrix(runs: dict) -> str:
    """One dot per sentence, filled when the whole sentence is right."""
    out = []
    for form, title in FORMS.items():
        found = {s: [x["right"] for x in runs[s, form, False, False]["scores"].values()] for s in SYSTEMS if (s, form, False, False) in runs}
        lines = "".join(f'<div class="line {s}"><b>{sum(right)}</b><span class="dots">{"".join(f"<i{' class=on' if x else ''}></i>" for x in right)}</span></div>' for s, right in found.items())
        detail = tip(f"{title}・{KEYS[False]}", ["拍正確"], {s: [f"{sum(right)}/{len(right)}"] for s, right in found.items()})
        out.append(f'<section class="part" tabindex="0"><h3>{title}</h3>{lines}{detail}</section>')
    return f'<div class="parts three matrix">{"".join(out)}</div>'


def stacked(lines: list[tuple[str, str, str, dict[str, int]]], top: int, step: int, label, mark) -> str:
    """One bar per line, cut into parts that get darker. A line: its class, name, number, parts; `mark` writes on a part."""
    axis = "".join(f'<i style="left:{100 * t / top:.2f}%">{label(t)}</i>' for t in range(0, top + 1, step))
    out = []
    for kind, name, total, parts in lines:
        whole = sum(parts.values())
        cuts = "".join(f'<i class="cut{i}" style="width:{100 * n / top:.3f}%">{mark(n) if n / top > 0.1 else ""}</i>' for i, (title, n) in enumerate(parts.items()))
        rows = "".join(f'<tr><th scope="row">{title}</th><td>{n:,}</td><td>{percent(n / whole)}</td></tr>' for title, n in parts.items())
        out.append(f'<div class="stack {kind}" tabindex="0"><p>{name}<b>{total}</b></p><div class="cuts" style="--step:{100 * step / top:.4f}%">{cuts}</div>'
                   f'<div class="tip" role="tooltip"><table><caption>{name}</caption><tbody>{rows}</tbody></table></div></div>')
    names = "".join(f'<li class="cut{i}">{title}</li>' for i, title in enumerate(lines[0][3]))
    return f'<ul class="key tints">{names}</ul><div class="axis bare" aria-hidden="true"><div>{axis}</div></div>{"".join(out)}'


def load_words() -> tuple[dict, dict]:
    """{system: its words with their ranks}; {system: what its dictionary holds}."""
    asked, ranks, about = None, {}, {}
    for s in SYSTEMS:
        with (ROOT / "results" / WORDS / f"{s}.tsv").open(encoding="utf-8", newline="") as f:
            ranks[s] = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        about[s] = json.loads((ROOT / "results" / WORDS / f"{s}.json").read_text(encoding="utf-8"))
        words = [(w["han"], w["keys"], w["toned"]) for w in ranks[s]]
        if words != (asked := asked or words):
            raise SystemExit(f"{s} was asked other words")
    return ranks, about


def dictionaries(about: dict) -> str:
    """How many Taiwanese words each dictionary has, TaigiKeyboard's with every source on. The Ministry's is one, whatever its settings."""
    ours, ministry, fhl = (about[s]["dictionary"] for s in ("taigikeyboard", "taiwanesetaigi", "taigihakka"))
    lines = [("taigikeyboard", SYSTEMS["taigikeyboard"], ours["all"]),
             ("taiwanesetaigi-no-word-mode", "教育部臺灣台語輸入法", ministry["default"]), ("taigihakka", SYSTEMS["taigihakka"], fhl["default"])]
    return stacked([(s, name, f"{sum(n.values()):,}", {SYLLABLES[k]: v for k, v in n.items()}) for s, name, n in lines],
                   180_000, 30_000, lambda t: f"{t // 10_000} 萬" if t else "0", lambda n: f"{n / 10_000:.1f} 萬")


def tops(ranks: dict, toned: bool) -> str:
    """Words of the sentences that are among the first K candidates."""
    groups = []
    for k in TOPS:
        found = {s: sum(0 < int(w["rank_toned" if toned else "rank"]) <= k for w in words) for s, words in ranks.items()}
        n = len(ranks["taigikeyboard"])
        between = {s: score.wilson(x, n) for s, x in found.items()}
        detail = tip(f"Top-{k}・{KEYS[toned]}", ["揣著", "比例", "95% 區間"], {s: [f"{x}/{n}", percent(x / n), "–".join(map(percent, between[s]))] for s, x in found.items()})
        groups.append((f"Top-{k}", {s: 100 * x / n for s, x in found.items()}, {s: [100 * b for b in between[s]] for s in found}, detail))
    return grouped(groups, (100, 10, 10), "%")


def usage(uses: dict) -> str:
    out = []
    for key, title, unit, scale in USES:
        detail = tip(title, [unit], {s: [number(u[key])] for s, u in uses.items()})
        out.append(f'<section class="part"><h3>{title}<small>{unit}</small></h3>{grouped([("", {s: u[key] for s, u in uses.items()}, {}, detail)], scale)}</section>')
    return f'<div class="parts three uses">{"".join(out)}</div>'


def curves(values: dict[str, list[float]], start: int, across: tuple[int, int], up: tuple[int, int], under: str) -> str:
    """A line per system. `across` and `up`: the end of an axis and a number every; `values` begin at `start`."""
    if (most := max(v for line in values.values() for v in line)) > up[0]:
        raise SystemExit(f"{most:.1f} is beyond the end of its axis, {up[0]}")
    lines = "".join(f'<polyline class="{s}" points="{" ".join(f"{100 * n / across[0]:.2f},{100 - 100 * v / up[0]:.2f}" for n, v in enumerate(line, start))}"/>' for s, line in values.items())
    side = "".join(f'<i style="top:{100 - 100 * t / up[0]:.2f}%">{t}</i>' for t in range(0, up[0] + 1, up[1]))
    foot = "".join(f'<i style="left:{100 * t / across[0]:.2f}%">{t}</i>' for t in range(0, across[0] + 1, across[1]))
    ends = {s: [number(line[0]), number(line[-1])] for s, line in values.items()}
    longest = start + max(map(len, values.values())) - 1
    return (f'<div class="curves" tabindex="0"><div class="side" aria-hidden="true">{side}</div>'
            f'<div class="field" style="--across:{100 * across[1] / across[0]:.3f}%;--up:{100 * up[1] / up[0]:.3f}%"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{lines}</svg></div>'
            f'<div class="foot" aria-hidden="true">{foot}</div><p>{under}</p>{tip(under, [str(start), str(longest)], ends)}</div>')


def speed(uses: dict) -> str:
    """How long a key takes: over all keys, and as the sentence gets longer, for those that convert whole sentences."""
    groups = [(title, {s: u["key_ms"][k] for s, u in uses.items()}, {}, tip(title, ["毫秒"], {s: [number(u["key_ms"][k])] for s, u in uses.items()})) for k, title in WAITS.items()]
    places = {s: u["key_ms_by_place"] for s, u in uses.items() if not u["by_word"]}
    return ('<div class="parts halves">'
            f'<section class="part"><h3>拍一齒愛等偌久<small>毫秒</small></h3>{grouped(groups, (200, 20, 40))}</section>'
            f'<section class="part"><h3>句愈長，拍一齒愛等偌久<small>毫秒</small></h3>{curves(places, 1, (40, 10), (120, 20), "第幾齒")}</section></div>')


def memory(uses: dict) -> str:
    return curves({s: u["memory_mb_by_sentence"] for s, u in uses.items()}, 0, (60, 10), (30, 5), "拍幾句")


def choices(name: str, options: dict[str, str]) -> str:
    """Radio buttons; style.css shows what they choose, so the page needs no script."""
    return "".join(f'<label><input type="radio" name="{name}" value="{value}"{"" if i else " checked"}>{title}</label>' for i, (value, title) in enumerate(options.items()))


def sentences(rows: list[dict], runs: dict) -> str:
    """The set itself: each sentence, its source, the keys, and what every input method wrote, the same outputs together."""
    out = []
    for form, toned in CONDITIONS:
        for by_word in WAYS:
            blocks = []
            for row in score.of_form(rows, form):
                name, groups = row["id"], {}
                for s in SYSTEMS:
                    if run := runs.get((s, form, toned, by_word)):
                        groups.setdefault(run["outputs"][name].strip(), []).append(s)
                judged = {o: runs[who[0], form, toned, by_word]["scores"][name] for o, who in groups.items()}
                kinds = "".join((" differ" if len(groups) > 1 else "", "" if all(j["right"] for j in judged.values()) else " wrong"))
                lines = []
                for output, who in sorted(groups.items(), key=lambda g: not judged[g[0]]["right"]):
                    j = judged[output]
                    verdict, kind = ("寫法無仝", "other") if j["right"] and not j.get("script", True) else ("正確", "yes") if j["right"] else ("毋著", "no")
                    names = "".join(f'<li class="{s}">{SYSTEMS[s]}</li>' for s in who)
                    lines.append(f'<div class="output"><svg class="{kind}" viewBox="0 0 24 24" role="img" aria-label="{verdict}"><title>{verdict}</title><use href="#{"cross" if kind == "no" else "check"}"/></svg><div><p>{escape(output) or "（無輸出）"}</p><ul class="key">{names}</ul></div></div>')
                beside = "".join(w["han"] for w in row["words"]) if form == "TL" else ""
                blocks.append(f'<li class="sentence{kinds}"><span class="id">{name}</span><div><h3 lang="nan">{escape(row["forms"][form])}</h3>'
                              f'<p class="from">{beside}{"・" if beside else ""}{SOURCES[row["register"]]}{" " + row["date"] if row["date"] else ""}</p>{"".join(lines)}</div></li>')
            out.append(f'<ol class="{form} {"toned" if toned else "plain"} {"word" if by_word else "whole"}">{"".join(blocks)}</ol>')
    controls = "".join(f"<fieldset>{choices(name, options)}</fieldset>" for name, options in (
        ("form", FORMS), ("keys", {"plain": KEYS[False], "toned": KEYS[True]}), ("way", {"whole": WAYS[False], "word": WAYS[True]}),
        ("show", {"all": "全部", "differ": "結果無仝", "wrong": "有毋著"})))
    return f'<div class="set"><div class="controls">{controls}</div>{"".join(out)}</div>'


def page() -> str:
    rows, runs, uses = load()
    ranks, about = load_words()
    charts = "".join((
        whole(runs, False),
        whole(runs, True),
        panel(WAYS[True], "", f'<section class="part"><h3>{RIGHT} <small lang="en">Sentence accuracy</small></h3>{rights(runs, CONDITIONS, (100, 10, 10), by_word=True)}</section>', wide=True),
        panel("一格一句", KEYS[False], matrix(runs), wide=True),
        panel('候選字正確率 <small lang="en">Top-K accuracy</small>', "", '<div class="parts halves">' + "".join(f'<section class="part"><h3>{KEYS[t]}</h3>{tops(ranks, t)}</section>' for t in KEYS) + "</div>", wide=True),
        panel("詞庫量", "", dictionaries(about), wide=True, keyed=False),
        panel("拍字速度", "", speed(uses), wide=True),
        panel("記憶體佮資源", "", f'<section class="part"><h3>拍愈濟句，記憶體用偌濟<small>MB</small></h3>{memory(uses)}</section>{usage(uses)}', wide=True),
        panel("試驗資料", "", sentences(rows, runs), wide=True, folded=True)))
    versions = "".join(f"<li>{escape(v)}</li>" for v in (f"台語齒盤 {uses['taigikeyboard']['version']}", f"教育部臺灣台語輸入法 {uses['taiwanesetaigi']['version']}",
                                                         f"信望愛台語客語輸入法 {uses['taigihakka']['version']}"))
    return f"""<!DOCTYPE html>
<html lang="nan-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>台語輸入法基準試驗 Taiwanese IME Benchmark</title>
<meta name="description" content="台語輸入法基準試驗：{RIGHT}、候選字正確率、詞庫量、拍字速度、記憶體。">
<link rel="stylesheet" href="style.css">
</head>
<body>
<svg class="icons" aria-hidden="true"><symbol id="check" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11"/><path d="M7 12.5l3.5 3.5L17 8.5"/></symbol><symbol id="cross" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11"/><path d="M8 8l8 8M16 8l-8 8"/></symbol></svg>
<header><h1><span>台語輸入法基準試驗</span> <span lang="en">Taiwanese IME Benchmark</span></h1></header>
<main>{charts}</main>
<footer><ul>{versions}<li><a href="{REPO}/tree/main/results">資料</a></li></ul></footer>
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
