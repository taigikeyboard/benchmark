# Taiwanese IME Benchmark

A benchmark of Taiwanese (Taigi) input methods on Windows, macOS and Linux, in three ways of writing: romanization, Hanji, and
Han-Lo, the mix of the two, after the usage of the magazine *Tâi-bûn Thong-sìn BONG Pò*.

Results: <https://taigikeyboard.tw/benchmark/>. TaigiKeyboard is one of the input methods tested, and has the same maintainer
as this benchmark.

The design is in [docs/design.md](docs/design.md), the proofreading guide in [ANNOTATION.md](ANNOTATION.md).

## The sets

The current set is `sets/c2/`: 60 sentences each in Hanji, Han-Lo and romanization, taken from published text, which is the
standard answer as it stands.

- Hanji: news of the public broadcaster's Taiwanese channel. Han-Lo: *BONG Pò*. Romanization: Pe̍h-ōe-jī articles from Iûnn
  Ún-giân's corpus of written Taiwanese, turned into Tâi-lô.
- `drawn.tsv`: the sentences drawn. `source.txt`: those used, with their readings and word boundaries, and why others were
  skipped. `rows.jsonl`: made from it, the items and the spellings accepted.
- `proof-a.jsonl`, `proof-b.jsonl`: the remarks of the two proofreaders, both language models.

`sets/w1/` is the list of all words in `c2`, for the candidate accuracy.

`sets/c1/` was the first set: 60 sentences written by a language model, five in each of 12 categories. Its results are in
`results/c1/`.

The `SHA256SUMS` of a set identifies it; quote it with any result.

To correct an item, change `source.txt` and build `rows.jsonl` and the checksums again. If the set has been run, score every
input method again.

```bash
make set
```

The common commands are in the `Makefile`; `make` lists them.

```bash
make serve
```

| Command | What it does |
|---|---|
| `uv run python corpus/script_table.py` | Counts the Han-Lo rule table `corpus/rules/script.tsv` from tsbp again, and prints how often authors pass it |
| `uv run python corpus/rows.py sets/c1/source.txt sets/c1/rows.jsonl` | `c1`: draft → aligned data, the three forms, automatic checks |
| `uv run python corpus/draw.py sets/c2/drawn.tsv` | `c2`: draws sentences from `../taigi-corpus` |
| `uv run python corpus/drawn.py sets/c2` | `c2`: annotation → items, checked to be identical to the text |
| `uv run python corpus/proofs.py …` | Merges the remarks of the two proofreaders |
| `uv run python corpus/kautian.py` | Builds the syllable table for scoring from the MOE dictionary |
| `uv run python runner/engine.py systems/<name>.json --form HAN TL [--toned] [--by-word]` | Types the set straight into an input method's engine, without a window; `--by-word` types one word at a time |
| `uv run python runner/engine.py systems/<name>.json --performance` | Measures the time per key, start, memory, CPU and installed size; run nothing else meanwhile |
| `uv run python runner/words.py systems/<name>.json` | Looks every word of `sets/w1` up, and counts the words of the dictionary |
| `uv run python runner/run.py systems/<name>.json --form HAN HL TL` | For an input method whose engine cannot be called: types the set on this Mac, which cannot be used meanwhile |
| `uv run python runner/run.py [systems/<name>.json] --restore` | After an interrupted run, puts your own dictionary and settings back |
| `uv run python score/score.py results/c2` | Scores the raw outputs and writes `scores.md` |
| `uv run python page/build.py dist` | Builds the public page from `results/` |
| `uv run python -m unittest discover tests` | The tests |

While `run.py` runs, the dictionary of the input method under test is moved beside its folder, to `….ime-benchmark-aside`. It is
put back and checked at the end.

Every run stops the input method at least twice. After six stops since the computer started, the program asks for a restart
first; otherwise macOS would switch the input method off in every app.

The programs in `corpus/` need the private `../taigi-corpus` beside this repository (the MOE dictionary, tsbp and the news).
Scoring, the page and the runners do not. Without it, `tests/test_score.py` is skipped and `tests/test_corpus.py` cannot run.
