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
SET = "c2"
FORMS = {"HAN": "全漢", "HL": "漢羅濫", "TL": "全羅"}
SYSTEMS = {"taigikeyboard": "台語齒盤", "taiwanesetaigi-no-word-mode": "教育部臺灣台語輸入法（單詞模式關）",
           "taiwanesetaigi": "教育部臺灣台語輸入法（單詞模式開）", "taigihakka": "信望愛台語客語輸入法"}
KEYS = {False: "無拍聲調", True: "有拍聲調"}
WAYS = {False: "規句拍", True: "字一个一个拍"}
SOURCES = {"taigitv_news": "公視台語台新聞", "tsbp": "台文通訊BONG報", "ungian_guliau_supin": "楊允言台語文語料庫"}
RIGHT = "規句 ê 字攏拍正確"
HYPHENS = "全羅有拍聲調 ê 時，信望愛加拍連字符"
# What, unit, and its scale: where it ends, a line every, a number every.
USES = (("memory_peak_mb", "記憶體上懸用量", "MB", (35, 5, 5)), ("cpu_ms_per_key", "拍一鍵 ê CPU 時間", "毫秒", (50, 5, 10)),
        ("key_ms_median", "拍一鍵愛等偌久，中位數", "毫秒", (50, 5, 10)), ("key_ms_p95", "拍一鍵愛等偌久，第 95 百分位", "毫秒", (120, 10, 20)))


def percent(x: float) -> str:
    return f"{x:.1%}"


def number(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}"


def load() -> tuple[list[dict], dict, dict]:
    """The sentences; {(system, form, toned, by word): its run with scores}; {system: resources}."""
    rows = [json.loads(line) for line in (ROOT / "sets" / SET / "rows.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = {(g["form"], g["toned"], g["confirm_by"] == "word"): g for g in json.loads((ROOT / "results" / SET / "scores.json").read_text(encoding="utf-8")) if g["platform"] == "engine"}
    runs, uses = {}, {}
    for system in SYSTEMS:
        home = ROOT / "results" / SET / "engine" / system
        uses[system] = json.loads((home / "resources.json").read_text(encoding="utf-8"))
        for meta_file in sorted(home.glob("*/meta.json")):
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            with (meta_file.parent / "out.tsv").open(encoding="utf-8", newline="") as f:
                outputs = {r["id"]: score.unescape(r["output"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
            form, toned, by_word, title = meta["form"], meta["toned"], meta["confirm_by"] == "word", f"{meta['name']} {meta['version']}"
            scores = {r["id"]: score.score(r, outputs[r["id"]], form, toned=toned) for r in score.of_form(rows, form)}
            group = groups[form, toned, by_word]
            found = group["systems"][title]
            if sum(s["right"] for s in scores.values()) != found["right"]["right"]:
                raise SystemExit(f"{title} {form}: scores.json is of other outputs")
            runs[system, form, toned, by_word] = {"title": title, "outputs": outputs, "scores": scores, "pairs": group["pairs"], "score": found}
    return rows, runs, uses


def tip(title: str, head: list[str], lines: dict[str, list[str]]) -> str:
    """The numbers behind a part of a chart, shown while the pointer or the keyboard is on it."""
    heads = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "".join(f'<tr class="{s}"><th scope="row">{SYSTEMS.get(s, s)}</th>{"".join(f"<td>{c}</td>" for c in cells)}</tr>' for s, cells in lines.items())
    return f'<div class="tip" role="tooltip"><table><caption>{title}</caption><thead><tr><td></td>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def panel(title: str, unit: str, content: str, wide: bool = False, folded: bool = False) -> str:
    """A rule and title, the unit beside it, then the key."""
    key = "".join(f'<li class="{s}">{name}</li>' for s, name in SYSTEMS.items())
    if folded:
        return f'<details class="wide"><summary><h2>{title}</h2></summary><ul class="key">{key}</ul>{content}</details>'
    return (f'<figure{" class=wide" if wide else ""}><figcaption><h2>{title}</h2>{f"<p>{unit}</p>" if unit else ""}</figcaption>'
            f'<ul class="key">{key}</ul>{content}</figure>')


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


def errors(runs: dict) -> str:
    groups = []
    for form, title in FORMS.items():
        found = {s: 100 * runs[s, form, False, False]["score"]["error_rate"] for s in SYSTEMS if (s, form, False, False) in runs}
        groups.append((title, found, {}, tip(f"{title}・{KEYS[False]}", ["拍毋著"], {s: [f"{v:.1f}%"] for s, v in found.items()})))
    return grouped(groups, (100, 10, 10), "%")


def slopes(runs: dict) -> str:
    """Without tones on the left, with tones on the right; the scale at the right, over its lines."""
    def y(share: float) -> float:
        return 340 - 320 * share

    out = []
    for form, title in FORMS.items():
        found = {s: [runs[s, form, t, False]["score"]["right"] for t in KEYS] for s in SYSTEMS if (s, form, True, False) in runs}
        grid = "".join(f'<path class="{"base" if t == 0 else "grid"}" d="M0 {y(t / 100)}H300"/><text class="tick" x="300" y="{y(t / 100) - 4}" text-anchor="end">{t}</text>'
                       for t in range(0, 101, 10))
        lines = "".join(f'<g class="{s}"><path class="line" d="M30 {y(a["share"]):.1f}L240 {y(b["share"]):.1f}"/>'
                        f'<circle cx="30" cy="{y(a["share"]):.1f}" r="5"/><circle cx="240" cy="{y(b["share"]):.1f}" r="5"/></g>' for s, (a, b) in found.items())
        detail = tip(title, list(KEYS.values()), {s: [f"{percent(r['share'])} ({r['right']})" for r in both] for s, both in found.items()})
        out.append(f'<section class="part" tabindex="0"><h3>{title}</h3><svg viewBox="0 0 300 364" role="img" aria-label="{title}">{grid}{lines}'
                   f'<text x="30" y="359" text-anchor="middle">{KEYS[False]}</text><text x="240" y="359" text-anchor="middle">{KEYS[True]}</text></svg>{detail}</section>')
    return f'<div class="parts three">{"".join(out)}</div>'


def matrix(runs: dict) -> str:
    """One dot per sentence, filled when the whole sentence is right."""
    out = []
    for form, title in FORMS.items():
        found = {s: [x["right"] for x in runs[s, form, False, False]["scores"].values()] for s in SYSTEMS if (s, form, False, False) in runs}
        lines = "".join(f'<div class="line {s}"><b>{sum(right)}</b><span class="dots">{"".join(f"<i{' class=on' if x else ''}></i>" for x in right)}</span></div>' for s, right in found.items())
        detail = tip(f"{title}・{KEYS[False]}", ["拍正確"], {s: [f"{sum(right)}/{len(right)}"] for s, right in found.items()})
        out.append(f'<section class="part" tabindex="0"><h3>{title}</h3>{lines}{detail}</section>')
    return f'<div class="parts three matrix">{"".join(out)}</div>'


def duels(runs: dict) -> str:
    """Sentences that only one of the two got right: TaigiKeyboard left of the middle line, the other right of it."""
    ours, out, top = "taigikeyboard", [], 45
    axis = "".join(f'<i style="left:{50 + 50 * t / top:.2f}%">{abs(t)}</i>' for t in range(-40, 41, 10))
    for theirs in list(SYSTEMS)[1:]:
        lines = []
        for form, toned in [(f, t) for f in FORMS for t in KEYS if (theirs, f, t, False) in runs]:
            a, b = runs[ours, form, toned, False], runs[theirs, form, toned, False]
            pair = next(p for p in a["pairs"] if {p["a"], p["b"]} == {a["title"], b["title"]})
            mine, other = (pair["a_only"], pair["b_only"]) if pair["a"] == a["title"] else (pair["b_only"], pair["a_only"])
            if max(mine, other) > top:
                raise SystemExit(f"{max(mine, other)} is beyond the end of its axis, {top}")
            p = pair["p_holm"]
            detail = tip(f"{FORMS[form]}・{KEYS[toned]}・p {'&lt; 0.001' if p < 0.001 else f'= {p:.2g}'}", ["干焦伊拍正確"], {ours: [str(mine)], theirs: [str(other)]})
            lines.append(f'<div class="group" tabindex="0"><span class="name">{FORMS[form]}<small>{KEYS[toned]}</small></span><div class="plot two" style="--step:{250 / top:.4f}%">'
                         f'<i class="bar left {ours}" style="width:{50 * mine / top}%"></i><i class="bar right {theirs}" style="width:{50 * other / top}%"></i></div>{detail}</div>')
        out.append(f'<section class="part"><h3>{SYSTEMS[ours]} 對<br>{SYSTEMS[theirs]}</h3><div class="grouped"><div class="axis" aria-hidden="true"><span></span><div>{axis}</div></div>'
                   f'{"".join(lines)}</div></section>')
    return f'<div class="parts three">{"".join(out)}</div>'


def usage(uses: dict) -> str:
    out = []
    for key, title, unit, scale in USES:
        detail = tip(title, [unit], {s: [number(u[key])] for s, u in uses.items()})
        out.append(f'<section class="part"><h3>{title}<small>{unit}</small></h3>{grouped([("", {s: u[key] for s, u in uses.items()}, {}, detail)], scale)}</section>')
    return f'<div class="parts four">{"".join(out)}</div>'


def choices(name: str, options: dict[str, str]) -> str:
    """Radio buttons; style.css shows what they choose, so the page needs no script."""
    return "".join(f'<label><input type="radio" name="{name}" value="{value}"{"" if i else " checked"}>{title}</label>' for i, (value, title) in enumerate(options.items()))


def sentences(rows: list[dict], runs: dict) -> str:
    """The set itself: each sentence, its source, the keys, and what every input method wrote, the same outputs together."""
    out = []
    for form in FORMS:
        for toned in KEYS:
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
    charts = "".join((
        panel(KEYS[False], "", '<div class="parts halves">'
              f'<section class="part"><h3>{RIGHT}</h3>{rights(runs, [(f, False) for f in FORMS], (60, 5, 10), by_word=False)}</section>'
              f'<section class="part"><h3>拍毋著 ê 字</h3>{errors(runs)}</section></div>', wide=True),
        panel(WAYS[True], "", f'<section class="part"><h3>{RIGHT}</h3>{rights(runs, [(f, t) for f in FORMS for t in KEYS], (100, 10, 10), by_word=True)}</section>', wide=True),
        panel("拍聲調差偌濟", f"{RIGHT}，%；{HYPHENS}", slopes(runs), wide=True),
        panel("一格一句", KEYS[False], matrix(runs), wide=True),
        panel("一對一基準試驗", "干焦一爿拍正確 ê 句數", duels(runs), wide=True),
        panel("記憶體佮速度", "干焦算轉換引擎；信望愛是字一个一个拍，閣有算候選字窗", usage(uses), wide=True),
        panel("試驗資料", "", sentences(rows, runs), wide=True, folded=True)))
    versions = "".join(f"<li>{escape(v)}</li>" for v in (f"台語齒盤 {uses['taigikeyboard']['version']}", f"教育部臺灣台語輸入法 {uses['taiwanesetaigi']['version']}",
                                                         f"信望愛台語客語輸入法 {uses['taigihakka']['version']}",
                                                         f"{uses['taigikeyboard']['os']}，Apple 晶片", f"題庫 {SET}，全漢、漢羅濫、全羅各 {len(rows) // 3} 句"))
    return f"""<!DOCTYPE html>
<html lang="nan-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>台語輸入法基準試驗 Taiwanese IME Benchmark</title>
<meta name="description" content="台語輸入法基準試驗：{RIGHT} ê 比例、記憶體佮速度。">
<link rel="stylesheet" href="style.css">
</head>
<body>
<svg class="icons" aria-hidden="true"><symbol id="check" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11"/><path d="M7 12.5l3.5 3.5L17 8.5"/></symbol><symbol id="cross" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11"/><path d="M8 8l8 8M16 8l-8 8"/></symbol></svg>
<header><h1><span>台語輸入法基準試驗</span> <span lang="en">Taiwanese IME Benchmark</span></h1></header>
<main>{charts}</main>
<footer><ul>{versions}<li><a href="{REPO}/blob/main/docs/design.md">方法</a></li><li><a href="{REPO}/tree/main/results">資料</a></li></ul></footer>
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
