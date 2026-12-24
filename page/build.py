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
FORMS = {"HAN": "全漢", "HL": "漢羅濫", "TL": "全羅"}
SYSTEMS = {"taigikeyboard": "TaigiKeyboard", "taiwanesetaigi-no-word-mode": "教育部（關閉單詞模式）", "taiwanesetaigi": "教育部（預設）"}
REGISTERS = {"chat": "聊天", "forum": "論壇", "service": "客服", "review": "評論", "subtitle": "字幕", "prose": "散文", "verse": "詩歌",
             "education": "教育", "travel": "旅遊", "tech": "科技", "news": "新聞", "health": "健康"}
USES = (("memory_peak_mb", "記憶體最高用量", "MB"), ("cpu_ms_per_key", "每個鍵用掉的 CPU 時間", "毫秒"),
        ("key_ms_median", "每個鍵的等待時間，中位數", "毫秒"), ("key_ms_p95", "每個鍵的等待時間，最慢的 5% 從這裡起", "毫秒"))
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


def panel(title: str, note: str, content: str, legend: bool = True) -> str:
    keys = "".join(f'<li class="{s}">{name}</li>' for s, name in SYSTEMS.items())
    return (f'<figure><figcaption><h2>{title}</h2><p>{note}</p></figcaption><div class="panel">'
            f'{f"<ul class=legend>{keys}</ul>" if legend else ""}{content}</div></figure>')


def dots(runs: dict) -> str:
    """A dot for the share of whole sentences right, a line for its 95% interval."""
    out = []
    for form, title in FORMS.items():
        lines = []
        for system, name in SYSTEMS.items():
            if run := runs.get((system, form, False)):
                rate = run["score"]["right"]
                low, high = rate["wilson95"]
                tip = f"{name}：{rate['right']} 句全對，{percent(rate['share'])}；95% 區間 {percent(low)}–{percent(high)}"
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
            f'<g class="{s}"><title>{SYSTEMS[s]}：不打聲調 {percent(a)}，打聲調 {percent(b)}</title><line x1="62" y1="{y(a):.1f}" x2="198" y2="{y(b):.1f}"/>'
            f'<circle cx="62" cy="{y(a):.1f}" r="5"/><circle cx="198" cy="{y(b):.1f}" r="5"/>'
            f'<text x="50" y="{at + 5:.1f}" text-anchor="end">{percent(a)}</text><text x="210" y="{to + 5:.1f}">{percent(b)}</text></g>'
            for (s, a, b), at, to in zip(found, left, right, strict=True))
        out.append(f'<section class="multiple"><h3>{title}</h3><svg viewBox="0 0 260 232" role="img" aria-label="{title}：不打聲調與打聲調的整句全對比例">'
                   f'<path class="grid" d="M62 20V190M198 20V190"/>{lines}'
                   '<text class="tick" x="62" y="224" text-anchor="middle">不打聲調</text><text class="tick" x="198" y="224" text-anchor="middle">打聲調</text></svg></section>')
    return f'<div class="slopes">{"".join(out)}</div>'


def squares(rows: list[dict], runs: dict) -> str:
    """One square per sentence, filled when the whole sentence is right."""
    kinds = list(dict.fromkeys(r["register"] for r in rows))
    out = []
    for system, name in SYSTEMS.items():
        right = dict(zip((r["id"] for r in rows), runs[system, "HAN", False]["right"], strict=True))
        cells = "".join('<span class="five">' + "".join(
            f'<i class="{"on" if right[r["id"]] else "off"}" title="{REGISTERS[k]}：{escape(r["forms"]["HAN"])}（{"對" if right[r["id"]] else "錯"}）"></i>'
            for r in rows if r["register"] == k) + "</span>" for k in kinds)
        out.append(f'<div class="squares {system}"><span class="name">{name}<b>{sum(right.values())}／{len(rows)}</b></span><div class="cells">{cells}</div></div>')
    labels = "".join(f"<span>{REGISTERS[k]}</span>" for k in kinds)
    return f'{"".join(out)}<div class="squares labels" aria-hidden="true"><span></span><div class="cells">{labels}</div></div>'


def bars(uses: dict) -> str:
    out = []
    for key, title, unit in USES:
        top = max(u[key] for u in uses.values())
        lines = "".join(f'<div class="row {s}" title="{SYSTEMS[s]}：{number(u[key])} {unit}"><span class="name">{SYSTEMS[s]}</span><span class="plot">'
                        f'<i class="bar" style="width:{u[key] / top:.2%}"></i></span><b>{number(u[key])}<small> {unit}</small></b></div>'
                        for s, u in uses.items())
        out.append(f'<section class="multiple"><h3>{title}</h3>{lines}</section>')
    return f'<div class="bars">{"".join(out)}</div>'


def table(runs: dict) -> str:
    lines, pairs = [], []
    for toned in (False, True):
        for form, title in FORMS.items():
            keys = "打聲調" if toned else "不打聲調"
            for system in SYSTEMS:
                if run := runs.get((system, form, toned)):
                    rate = run["score"]["right"]
                    lines.append(f'<tr><td>{title}</td><td>{keys}</td><th scope="row">{escape(run["title"])}</th><td>{rate["right"]}</td><td>{percent(rate["share"])}</td>'
                                 f'<td>{"–".join(percent(x) for x in rate["wilson95"])}</td><td>{percent(run["score"]["error_rate"])}</td></tr>')
            for p in runs["taigikeyboard", form, toned]["pairs"]:
                verdict = f"差距顯著（p = {p['p_holm']:.2g}）" if p["p_holm"] < 0.05 else "無顯著差異"
                pairs.append(f'<li>{title}、{keys}：{escape(p["a"])} 對 {escape(p["b"])}，只有前者對 {p["a_only"]} 句，只有後者對 {p["b_only"]} 句，{verdict}。</li>')
    return ('<details><summary>所有數字與統計檢定</summary><div class="scroll"><table><thead><tr><th scope="col">形式</th><th scope="col">按鍵</th>'
            '<th scope="col">輸入法</th><th scope="col">全對句數</th><th scope="col">整句全對</th><th scope="col">95% 區間</th><th scope="col">錯字率</th></tr></thead>'
            f'<tbody>{"".join(lines)}</tbody></table></div><ul class="pairs">{"".join(pairs)}</ul></details>')


def sentences(rows: list[dict], runs: dict) -> str:
    out = []
    for i, row in enumerate(rows):
        parts = []
        for form, title in FORMS.items():
            lang = ' lang="nan-Latn-TW"' if form == "TL" else ""
            lines = [f'<dt>{title}</dt><dd{lang}>{escape(row["forms"][form])}</dd>']
            for system, name in SYSTEMS.items():
                if run := runs.get((system, form, False)):
                    mark = "✓ 對" if run["right"][i] else "✗ 錯"
                    lines.append(f'<dt class="system {system}">{name} {mark}</dt><dd{lang}>{escape(run["outputs"][row["id"]])}</dd>')
            parts.append(f'<dl>{"".join(lines)}</dl>')
        out.append(f'<details><summary>{escape(row["forms"]["HAN"])} <small>{REGISTERS[row["register"]]}</small></summary>'
                   f'<p class="note">華語：{escape(row["zh"])}</p>{"".join(parts)}</details>')
    return "".join(out)


def page() -> str:
    rows, runs, uses = load()
    best = max(run["score"]["right"]["share"] for (_, form, toned), run in runs.items() if form == "HAN" and not toned)
    charts = [
        panel("不打聲調：整句全對的比例", "點是 60 句裡全對的比例，橫線是 95% 區間。區間很寬，差距不到約 16 個百分點通常分不出高下。", dots(runs)),
        panel("打不打聲調，差多少", "左邊不打聲調，右邊打聲調；第 1、4 調照一般習慣不打調號。", slopes(runs)),
        panel("一格一句：哪些句子打對了", "全漢、不打聲調。填滿的格子表示整句全對，每類 5 句。", squares(rows, runs), legend=False),
        panel("記憶體與速度", f"一個引擎行程連續打完 60 句，重複 {min(u['runs'] for u in uses.values())} 次取中位數；{uses['taigikeyboard']['os']}，Apple 晶片。"
              "只算轉換引擎，不含候選字視窗，也不含直接從檔案對映的詞庫。", bars(uses)),
    ]
    return f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>台語輸入法評測</title>
<meta name="description" content="照讀音打一句台語，中途不選字，輸入法寫出來的整句對不對？全漢、漢羅濫、全羅三種形式的評測。">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header>
<p class="site">台語輸入法評測</p>
<h1>照讀音打一整句台語，最好的也只對 {percent(best)}</h1>
<p class="lead">不打聲調、中途不選字，60 句裡有幾句從頭到尾都對？全漢、漢羅濫（BONG報標準）、全羅各自計分。</p>
<p>TaigiKeyboard（台語齒盤）和這個評測是同一位維護者。題目、原始輸出與計分程式全部公開在 <a href="{REPO}">GitHub</a>，每個數字都能重算。</p>
</header>
<main>
{"".join(charts)}
<p>教育部的 TaiwaneseTaigi 只有漢字和台羅兩種輸出，所以沒有漢羅濫的成績。它的「單詞模式」預設開啟，會盡量把每個音節當成單獨的詞，打整句時吃虧，所以關閉後的成績也列出來。</p>
{table(runs)}
<section><h2>每一句的輸出</h2><p class="note">不打聲調的結果。同樣的詞有其他認可的寫法時也算對。</p>{sentences(rows, runs)}</section>
<section><h2>方法與限制</h2>
<ul>
<li>直接呼叫輸入法的轉換引擎，不經過視窗。每句都用新的行程和空白的學習資料，所以量不到「用久了會更準」。</li>
<li>TaigiKeyboard 測的是開發中的最新版本，不是公開發行版；教育部的是公開發行版。</li>
<li>題目由語言模型依教育部《臺灣台語常用詞辭典》撰寫，再由兩個模型校對，沒有經過真人逐句校對。發現錯誤會更正，並把所有輸入法一起重新計分。</li>
<li>題目現在已經公開。之後的版本若看過這些句子，成績就不能再當成盲測。</li>
<li>目前只在 macOS 上執行。TaigiKeyboard 的引擎以 macOS、Windows、Linux 三種設定各跑一次，輸出完全相同。</li>
</ul>
<p><a href="{REPO}/blob/main/docs/design.md">完整設計</a>　<a href="{REPO}/tree/main/results">原始輸出</a>　<a href="{REPO}/issues">回報錯誤</a></p>
<p class="note">題庫 c1，SHA-256 <code>{score.digest(ROOT / "sets/c1/rows.jsonl")}</code></p></section>
</main>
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
