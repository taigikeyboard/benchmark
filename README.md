# benchmark

台語輸入法評測：Windows、macOS、Linux；全羅、全漢、漢羅濫（BONG報標準）。
成績：<https://taigikeyboard.tw/benchmark/>。TaigiKeyboard 也在受測之列，與本評測是同一位維護者。

設計見 [docs/design.md](docs/design.md)，校對規範見 [ANNOTATION.md](ANNOTATION.md)。

## 題庫

正式題庫是 `sets/c1/`，60 句，12 類各 5 句。

- `source.txt`：題目原始檔；`rows.jsonl`：由它產生的三種標準答案。
- `draft.txt`、`proof-a.jsonl`、`proof-b.jsonl`：初稿與兩位語言模型校對者的意見。
- `SHA256SUMS`：題庫雜湊，評測紀錄要附上。

更正題目：改 `source.txt`，重跑 `rows.py`，再更新雜湊。已經跑過評測的話，所有輸入法一起重新計分。

```bash
uv run python corpus/rows.py sets/c1/source.txt sets/c1/rows.jsonl && (cd sets/c1 && shasum -a 256 source.txt rows.jsonl > SHA256SUMS)
```

常用的指令在 `Makefile`，直接打 `make` 會列出來：

```bash
make serve
```

| 指令 | 做什麼 |
|---|---|
| `uv run python corpus/script_table.py` | 由 tsbp 重算漢羅規則表 `corpus/rules/script.tsv`，並印出作者通過率 |
| `uv run python corpus/rows.py sets/c1/source.txt sets/c1/rows.jsonl` | 草稿 → 對齊資料、三種形式、程式檢查 |
| `uv run python corpus/proofs.py …` | 合併兩位模型校對者的意見 |
| `uv run python corpus/kautian.py` | 由教典重建計分用的音節表 |
| `uv run python runner/engine.py systems/<名字>.json --form HAN TL [--toned] [--by-word]` | 直接呼叫輸入法的引擎跑題庫，不經過視窗；`--by-word` 一次打一個詞 |
| `uv run python runner/engine.py systems/<名字>.json --resources` | 量引擎的記憶體、CPU 與每個鍵的等待時間；期間不要跑別的程式 |
| `uv run python runner/run.py systems/<名字>.json --form HAN HL TL` | 沒有引擎可呼叫的輸入法：在這台 Mac 上實際打一遍題庫；期間電腦不能用 |
| `uv run python runner/run.py [systems/<名字>.json] --restore` | 執行被中斷後，把自己的詞庫和設定放回去 |
| `uv run python score/score.py results` | 由原始輸出計分，寫出 `scores.md` |
| `uv run python page/build.py dist` | 由 `results/` 產生公開頁面 |
| `uv run python -m unittest discover tests` | 測試 |

用 `run.py` 執行時，受測輸入法的詞庫會先移到旁邊的 `….ime-benchmark-aside`，結束後放回並核對。

每次執行會停止輸入法 2 次以上。開機後停滿 6 次，程式會要求先重新開機，否則 macOS 會在所有 app 裡停用它。

`corpus/` 的程式需要旁邊有私有的 `../taigi-corpus`（教典與 tsbp）；計分、頁面與執行程式不需要。沒有它時，`tests/test_score.py` 會跳過，`tests/test_corpus.py` 無法執行。
