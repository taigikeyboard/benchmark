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
FORMS = {"HAN": "全漢", "HL": "漢羅濫", "TL": "全羅"}
SYSTEMS = {"taigikeyboard": "TaigiKeyboard", "taiwanesetaigi-no-word-mode": "教育部（單詞模式關）", "taiwanesetaigi": "教育部（原底設定）",
           "taigihakka": "Taigi-Hakka IME"}
KEYS = {False: "無拍聲調", True: "有拍聲調"}
REGISTERS = {"chat": "開講", "forum": "論壇", "service": "客服", "review": "評論", "subtitle": "字幕", "prose": "散文", "verse": "詩",
             "education": "教育", "travel": "旅遊", "tech": "科技", "news": "新聞", "health": "健康"}
# What, unit, and its scale: where it ends, a line every, a number every.
USES = (("memory_peak_mb", "記憶體上懸用量", "MB", (35, 5, 5)), ("cpu_ms_per_key", "拍一鍵 ê CPU 時間", "毫秒", (50, 5, 10)),
        ("key_ms_median", "拍一鍵愛等偌久，中位數", "毫秒", (50, 5, 10)), ("key_ms_p95", "拍一鍵愛等偌久，第 95 百分位", "毫秒", (120, 10, 20)))


def percent(x: float) -> str:
    return f"{x:.1%}"


def number(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}"


def load() -> tuple[list[dict], dict, dict]:
    """The sentences; {(system, form, toned, by word): its run with scores}; {system: resources}."""
    rows = [json.loads(line) for line in (ROOT / "sets/c1/rows.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = {(g["form"], g["toned"], g["confirm_by"] == "word"): g for g in json.loads((ROOT / "results/scores.json").read_text(encoding="utf-8")) if g["platform"] == "engine"}
    runs, uses = {}, {}
    for system in SYSTEMS:
        home = ROOT / "results/engine" / system
        uses[system] = json.loads((home / "resources.json").read_text(encoding="utf-8"))
        for meta_file in sorted(home.glob("*/meta.json")):
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            with (meta_file.parent / "out.tsv").open(encoding="utf-8", newline="") as f:
                outputs = {r["id"]: score.unescape(r["output"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
            form, toned, by_word, title = meta["form"], meta["toned"], meta["confirm_by"] == "word", f"{meta['name']} {meta['version']}"
            right = [score.score(r, outputs[r["id"]], form, toned=toned)["right"] for r in rows]
            group = groups[form, toned, by_word]
            found = group["systems"][title]
            if sum(right) != found["right"]["right"]:
                raise SystemExit(f"{title} {form}: scores.json is of other outputs")
            runs[system, form, toned, by_word] = {"title": title, "right": right, "pairs": group["pairs"], "score": found}
    return rows, runs, uses


def tip(title: str, head: list[str], lines: dict[str, list[str]]) -> str:
    """The numbers behind a part of a chart, shown while the pointer or the keyboard is on it."""
    heads = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "".join(f'<tr class="{s}"><th scope="row">{SYSTEMS.get(s, s)}</th>{"".join(f"<td>{c}</td>" for c in cells)}</tr>' for s, cells in lines.items())
    return f'<div class="tip" role="tooltip"><table><caption>{title}</caption><thead><tr><td></td>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def panel(title: str, unit: str, content: str, wide: bool = False) -> str:
    """An orange rule and title, the unit beside it, then the key."""
    key = "".join(f'<li class="{s}">{name}</li>' for s, name in SYSTEMS.items())
    return (f'<figure{" class=wide" if wide else ""}><figcaption><h2>{title}</h2><p>{unit}</p></figcaption>'
            f'<ul class="key">{key}</ul>{content}</figure>')


def grouped(groups: list[tuple[str, dict, dict, str]], scale: tuple[int, int, int]) -> str:
    """Bars side by side under an axis at the top. A group: its name, its values, their intervals, its tip."""
    top, step, numbered = scale
    axis = "".join(f'<i style="left:{100 * t / top:.2f}%">{t}</i>' for t in range(0, top + 1, numbered))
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
        detail = tip(f"{FORMS[form]}・{KEYS[toned]}", ["拍著", "比例", "95% 區間"],
                     {s: [f"{r['right']}/60", percent(r["share"]), "–".join(percent(x) for x in r["wilson95"])] for s, r in found.items()})
        name = FORMS[form] + (f"<small>{KEYS[toned]}</small>" if by_word else "")
        groups.append((name, {s: 100 * r["share"] for s, r in found.items()}, {s: [100 * x for x in r["wilson95"]] for s, r in found.items()}, detail))
    return grouped(groups, scale)


def errors(runs: dict) -> str:
    groups = []
    for form, title in FORMS.items():
        found = {s: 100 * runs[s, form, False, False]["score"]["error_rate"] for s in SYSTEMS if (s, form, False, False) in runs}
        groups.append((title, found, {}, tip(f"{title}・{KEYS[False]}", ["拍毋著"], {s: [f"{v:.1f}%"] for s, v in found.items()})))
    return grouped(groups, (100, 10, 10))


def slopes(runs: dict) -> str:
    """Without tones on the left, with tones on the right; the scale at the right, over its lines."""
    def y(share: float) -> float:
        return 340 - 320 * share / 0.8

    out = []
    for form, title in FORMS.items():
        found = {s: [runs[s, form, t, False]["score"]["right"] for t in KEYS] for s in SYSTEMS if (s, form, True, False) in runs}
        grid = "".join(f'<path class="{"base" if t == 0 else "grid"}" d="M0 {y(t / 100)}H300"/><text class="tick" x="300" y="{y(t / 100) - 4}" text-anchor="end">{t}</text>'
                       for t in range(0, 81, 10))
        lines = "".join(f'<g class="{s}"><path class="line" d="M30 {y(a["share"]):.1f}L240 {y(b["share"]):.1f}"/>'
                        f'<circle cx="30" cy="{y(a["share"]):.1f}" r="5"/><circle cx="240" cy="{y(b["share"]):.1f}" r="5"/></g>' for s, (a, b) in found.items())
        detail = tip(title, list(KEYS.values()), {s: [f"{percent(r['share'])} ({r['right']}/60)" for r in both] for s, both in found.items()})
        out.append(f'<section class="part" tabindex="0"><h3>{title}</h3><svg viewBox="0 0 300 364" role="img" aria-label="{title}">{grid}{lines}'
                   f'<text x="30" y="359" text-anchor="middle">{KEYS[False]}</text><text x="240" y="359" text-anchor="middle">{KEYS[True]}</text></svg>{detail}</section>')
    return f'<div class="parts three">{"".join(out)}</div>'


def matrix(rows: list[dict], runs: dict) -> str:
    """One dot per sentence, filled when the whole sentence is right; one column per kind of text."""
    right = {s: dict(zip((r["id"] for r in rows), runs[s, "HAN", False, False]["right"], strict=True)) for s in SYSTEMS}
    names = "".join(f'<span class="name">{name}<b>{sum(right[s].values())}/{len(rows)}</b></span>' for s, name in SYSTEMS.items())
    columns = []
    for kind in dict.fromkeys(r["register"] for r in rows):
        ids = [r["id"] for r in rows if r["register"] == kind]
        dots = "".join(f'<span class="five {s}">' + "".join(f'<i{" class=on" if right[s][i] else ""}></i>' for i in ids) + "</span>" for s in SYSTEMS)
        detail = tip(REGISTERS[kind], ["拍著"], {s: [f"{sum(right[s][i] for i in ids)}/{len(ids)}"] for s in SYSTEMS})
        columns.append(f'<div class="column" tabindex="0">{dots}<span class="kind">{REGISTERS[kind]}</span>{detail}</div>')
    return f'<div class="matrix"><div class="names">{names}</div>{"".join(columns)}</div>'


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
            p = pair["p_holm"]
            detail = tip(f"{FORMS[form]}・{KEYS[toned]}・p {'&lt; 0.001' if p < 0.001 else f'= {p:.2g}'}", ["干焦伊拍著"], {ours: [str(mine)], theirs: [str(other)]})
            lines.append(f'<div class="group" tabindex="0"><span class="name">{FORMS[form]}<small>{KEYS[toned]}</small></span><div class="plot two" style="--step:{250 / top:.4f}%">'
                         f'<i class="bar left {ours}" style="width:{50 * mine / top}%"></i><i class="bar right {theirs}" style="width:{50 * other / top}%"></i></div>{detail}</div>')
        out.append(f'<section class="part"><h3>TaigiKeyboard 對 {SYSTEMS[theirs]}</h3><div class="grouped"><div class="axis" aria-hidden="true"><span></span><div>{axis}</div></div>'
                   f'{"".join(lines)}</div></section>')
    return f'<div class="parts three">{"".join(out)}</div>'


def usage(uses: dict) -> str:
    out = []
    for key, title, unit, scale in USES:
        detail = tip(title, [unit], {s: [number(u[key])] for s, u in uses.items()})
        out.append(f'<section class="part"><h3>{title}<small>{unit}</small></h3>{grouped([("", {s: u[key] for s, u in uses.items()}, {}, detail)], scale)}</section>')
    return f'<div class="parts four">{"".join(out)}</div>'


def page() -> str:
    rows, runs, uses = load()
    charts = "".join((
        panel("規句拍著", f"{KEYS[False]}，60 句 ê %，幼線是 95% 區間", rights(runs, [(f, False) for f in FORMS], (40, 5, 5), by_word=False)),
        panel("拍毋著 ê 字", f"{KEYS[False]}，%", errors(runs)),
        panel("一詞一詞拍，規句拍著", "逐詞拍煞就確認，60 句 ê %，幼線是 95% 區間", rights(runs, [(f, t) for f in FORMS for t in KEYS], (100, 10, 10), by_word=True), wide=True),
        panel("拍聲調差偌濟", "規句拍著，%", slopes(runs), wide=True),
        panel("一格一句", f"全漢，{KEYS[False]}", matrix(rows, runs), wide=True),
        panel("一對一比較", "干焦一爿拍著 ê 句數", duels(runs), wide=True),
        panel("記憶體佮速度", "干焦算轉換引擎；Taigi-Hakka IME 是一詞一詞拍，閣有算候選字窗", usage(uses), wide=True)))
    versions = "".join(f"<li>{escape(v)}</li>" for v in (f"TaigiKeyboard {uses['taigikeyboard']['version']}", f"教育部 TaiwaneseTaigi {uses['taiwanesetaigi']['version']}",
                                                         f"信望愛 Taigi-Hakka IME {uses['taigihakka']['version']}",
                                                         f"{uses['taigikeyboard']['os']}，Apple 晶片", "題庫 c1，60 句"))
    return f"""<!DOCTYPE html>
<html lang="nan-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>台語輸入法比較</title>
<meta name="description" content="台語輸入法比較：規句拍著 ê 比例、記憶體佮速度。">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><h1>台語輸入法比較</h1></header>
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
