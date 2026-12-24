# Design of the Taiwanese IME Benchmark

> Status: the current set is `c2` (published text, 60 sentences per form, §5.6), run on 2026-12-24. The results of `c1` (60
> generated sentences) stay in `results/c1/`. Tested: TaigiKeyboard, the Ministry of Education's TaiwaneseTaigi ("MOE"
> below), and FHL's Taigi-Hakka IME ("FHL").
> Sections marked "verified" were written after reading the code or computing the data; "to be verified" waits for the trials
> of phase 0.

Sources that are named often: **kautian** is the MOE's dictionary of frequently used Taiwanese; **BONG Pò** is the magazine
*Tâi-bûn Thong-sìn BONG Pò*, and **tsbp** its text in `taigi-corpus`; **Taigi TV** is the public broadcaster's Taiwanese channel.

## 1. The question

Someone types a Taiwanese sentence by its sound and picks no candidates on the way. Is the text that the input method writes
right?

- **Platforms**: Windows, macOS, Linux, key by key. Where the engine can be called directly, it is; otherwise the installed
  input method is tested (§6.4).
- **Performance**: time per key, start, memory, CPU time, size (§7.5).
- **Three ways of writing**, each scored and ranked by itself and never added up:

| Code | Form | Example |
|---|---|---|
| `TL` | Romanization (Tâi-lô) | hong-thai beh lâi--ah |
| `HAN` | Hanji | 風颱欲來矣 |
| `HL` | Han-Lo, the mix of both, as BONG Pò writes | 風颱beh來--ah |

- **Not tested**: phone keyboards, how pleasant the candidate window is, how an input method does after it has learned.

## 2. What it builds on

| Practice | Source | Here |
|---|---|---|
| One program sends the same keys to every input method and reads only the text field | ime-benchmark-system `runner/ImeBench.cs` | Adopted, for three platforms (§6) |
| Raw output, versions, settings and hashes are all public; scores are computed from the raw output | Same, README "Measuring", "Sharing results" | Adopted (§6.4) |
| For a blind set, the hash is published first and the content after the run | Same, `heldout/c1_commitments.txt` | Adopted (§5.5) |
| Judges who cannot see the input method's name grade wrong output A, B or C | Same, `JUDGE.md` | Adopted as a secondary measure (§7.3) |
| The protocol is registered before the run, and changes state when they were made | Project-Key `tools/fair-eval/PROTOCOL.md` | Adopted (§8) |
| Automatic proposal → two proofreaders correct it independently → an arbiter decides | Same, §3 and `ANNOTATION.md` | The first two steps; disagreements are settled from kautian by the model that wrote the sentences (§5.4) |
| Whole-sentence accuracy first; Wilson intervals, paired bootstrap, exact McNemar, Holm correction | Same, §5 and `score.py` | Adopted (§7) |
| Categories weigh the same; real and generated text are reported apart | Same, §7.4 | Adopted |
| Learning off, the person's data moved away | Same, §3a | Adopted |
| A secondary condition with text before the sentence | Same, §4 | Not in `c1`: that text would have to be written and proofread too; to be added once there is data |

**Deliberately not adopted**

- Readings proposed by the dictionary of an input method under test (annotator A of Project-Key is McBopomofo): that favours
  it. Only kautian is used here.

## 3. Why new sentences were needed (verified)

- **The existing Han-Lo and parallel corpora are used up.** tsbp, iCorpus and kautian's examples are training or evaluation
  data of taigi-segmenter (its `README.md`, § Evaluation).
- **BONG Pò has little recent text in public.** Its site has 23 articles of 2025–2026, mostly tables of contents, with about
  7,500 Hanji.
- **The Mandarin–Taiwanese dictionaries fill the gap, but kautian covers only a part.**

| Source | Content | Use here |
|---|---|---|
| kautian (`kautian.ods`), sheet of words by place | 12,271 rows, but repeated for each accent: only 982 Mandarin entries | Choosing the Taiwanese word for a Mandarin one; authoritative |
| kautian, examples | 17,906 rows of Hanji, romanization and Mandarin side by side | Models of style for the writer; **never** test items |
| kautian, variant characters | 3,126 rows | Folding variants when scoring |
| kautian, other readings and accents | 1,777 and 407 rows | Other correct readings, accents |
| Tâi-Hôa online dictionary, iTaigi | 91,331 and 19,775 entries with Mandarin | Modern words that kautian lacks; only as **supporting evidence** |

Of 20 everyday Mandarin words picked at random (food delivery, health card, returning goods, freight and so on), every one is in
at least one of the last two dictionaries. Of the 501 words of `c1`, kautian has 475, the others 17, and 9 are in none.

## 4. Turning BONG Pò's usage into rules that can be scored

No published style guide of BONG Pò was found, so the standard is derived from the articles it printed.

**What could be derived** (verified, see taigikeyboard `docs/reports/2026-12-07-hanlo-usage-tsbp.md`)

- Most articles declare "the MOE's recommended Hanji and Tâi-lô": 1,146 in its two wordings, against 245 with Pe̍h-ōe-jī (POJ).
  → Hanji follow kautian; romanization is TL, and POJ is turned into TL before comparing.
- What is written in romanization is mostly function words; the 300 commonest words make up 80% of all romanized ones.
- Some words are common both ways and the meaning decides: 愛 is mostly `ài` for "must", and 愛 for "love".

**The rule**: each word falls into one of three classes, by how often tsbp romanizes it.

| Class | Romanized | Standard answer |
|---|---|---|
| Always romanized | ≥ 90% | Romanization only: `tī` `beh` `kā` `hōo` `lóng` |
| Always Hanji | ≤ 10% | Hanji only: 來, 好, 有, 是 |
| Either | Between | Both, and the authors' usual one is recorded |

**The authors' own articles set the threshold** (verified, `corpus/script_table.py`, 2026-12-24). Counted on 1,735 articles, then
checked on 417 others: how many of their sentences keep the rule throughout?

| Threshold | Share of words that are "either" | Authors' sentences that keep the rule | Sentences of 9–16 words |
|---|---|---|---|
| 80/20 | 2.4% | 90.9% | 83.8% |
| **90/10** | 16.1% | **96.5%** | 96.0% |

80/20 would fail 的, 會, 著 and 阮, which authors do write both ways, so 90/10 it is. Only sentences in which every word could be
identified count, so the true rate is a little lower.

- `HL` has two scores side by side: "words right", in Hanji or romanization, and "words and script right" (§7.2), next to the
  authors' own rate.
- Word boundaries come from kautian's entries alone, never from the dictionary of an input method under test; a word counts only
  where longest matching gives the same result from both ends.
- The readings of a word of several syllables are counted together, and not at all where a reading could be another word. Common
  words that are ambiguous were decided by a person, in `corpus/rules/frequent.txt`.
- Words seen fewer than 20 times are Hanji by default, whatever their share; words for which kautian recommends no Hanji are
  romanized. Corrections to the set can change this.
- Where the meaning decides the script (`ài`/愛), the writer picks one to fit the sentence.
- Loanwords and names stay as the sentence has them; where both ways are reasonable, they are "either".

**Known limit**: taigi-segmenter's converter, and other input methods, may have learned from tsbp. The standard comes from it, so
this cannot be avoided, and reports have to say so.

## 5. The sentences: written with dictionaries, proofread by two models

### 5.1 One aligned source, three forms

Each sentence is kept once, aligned word by word. The three standard answers and all keys are generated from it, so they cannot
contradict each other.

```json
{"id": "c1-chat-0001", "register": "chat", "route": "zh", "zh": "颱風要來了",
 "words": [
  {"han": "風颱", "tl": "hong-thai", "script": "han", "src": "kautian"},
  {"han": "欲",   "tl": "beh",       "script": "lo",  "src": "kautian"},
  {"han": "來",   "tl": "lâi",       "script": "han", "src": "kautian"},
  {"han": "矣",   "tl": "--ah",      "script": "lo",  "src": "kautian"}]}
```

`script` is `han`, `lo` or `either`. `alts`, optional, holds other sentences that make sense and have the same keys. `src` is the
authority: `kautian`, `taihoa`, `itaigi`, `human`.

### 5.2 Where the items come from

| Route | How | What it guards against |
|---|---|---|
| `zh`, from Mandarin | The Mandarin of Project-Key's third batch, with the equivalents that the dictionaries give, rewritten in Taiwanese | Narrow subjects; the categories compare with Project-Key's |
| `dict`, from a dictionary | One entry and sense of kautian is drawn, a new sentence is written straight in Taiwanese, and Mandarin is added after | A set that is all Mandarin in Taiwanese dress |
| `real`, by people | Newly written by invitation, or from articles published after the set was frozen | Generated sentences that are unlike real ones |

- Project-Key's Mandarin is public, but the Taiwanese is new, and no input method has seen it.
- The model was asked to "say this", not to "translate this word for word".
- kautian's examples serve only as models of style.

**Categories and numbers**

- 12 categories: chat, forum, service, review, subtitle, prose, verse, education, travel, tech, news, health. Project-Key's other
  seven (legal, academic, finance, gazette, prompt, speech, wiki) are left out, because fewer people write them in Taiwanese.
- `c1` has 5 sentences per category, 3 `zh` and 2 `dict`, **60 in all** (settled 2026-12-24).
- `real` is not in `c1`; if it is made, it becomes a set of its own with scores of its own.
- A public development set, 20 per category, is to be written separately for debugging; `c1` must not be used for that.
- Every sentence has 4–40 syllables, one clause, and no punctuation, digits or English.
- Every word needs a way to be written in Hanji. kautian has 189 entries with romanization in them (such as `mi-sín`), which
  cannot be tested in Hanji; `c1` excluded them when it was written and recorded how many.

With 60 sentences, the 95% interval of one accuracy is at most about ±12 points. If two input methods disagree on 20% of the
sentences, a difference of about 16 points or more can be detected (power 80%). With 5 sentences each, categories are not ranked
by themselves. With 1,200 sentences the two numbers would be ±2.8 and 3.6.

### 5.3 Automatic checks

Sentences that fail go back or are flagged; none is dropped in silence.

1. Every TL syllable is legal, and there are as many Hanji as syllables.
2. Every pair of Hanji and reading is looked up in kautian. What is not there is flagged, with what the other dictionaries say.
   Example: 會記得 `ē-kì-tit` is no entry of kautian, so it is flagged.
3. Traces of Mandarin: 的, 不, 沒, 他們, 在 and the like are flagged unless they belong to a Taiwanese word in kautian.
4. Duplicates: compared as TL syllables with every source in `taigi-corpus`; 8 syllables in a row that match mean rejection, and
   shorter sentences are compared whole. Only as syllables can repeats across Hanji, Han-Lo and POJ be found.

### 5.4 Proofreading

```
model writes → automatic checks → proofreader A ┐
                                  proofreader B ┴→ remarks applied after kautian → frozen
```

- **Proofreaders A and B**: two different Claude models (Opus and Sonnet), each in a session of its own, check Hanji, readings,
  choice of words and word boundaries. They see neither each other nor the output of any input method. The rule table decides the
  script of Han-Lo.
- At least one of them had a remark on 11 of the 60 sentences. Remarks were applied after a look in kautian; where the two
  differed, the one closer to kautian was taken.
- Four sentences with deliberate mistakes were mixed in. Both found all four, and they were removed.
- **Other right answers**: without tones or context, the same keys can stand for another sentence that makes sense. Those are
  recorded in `alts`.

### 5.5 Blind sets and freezing

1. The protocol, the programs and the scoring rules are committed first.
2. The set is frozen: only its SHA-256 is published, and the content is kept in private.
3. The versions, models and dictionaries tested must all be **older than the day on which writing `c1` began**, when their hashes
   were recorded. Older than the publication is not enough, because the maintainer has seen the items by then.
4. After the run, the items, outputs and proofreading are published. From then on that set can only serve development, and the
   next (`c2`) is made anew.

A test set must not be used for training, tuning or choosing models, taigi-segmenter's and TaigiKeyboard's included.

### 5.6 `c2`: the published text is the standard answer

After seeing the results of `c1`, the maintainer decided (2026-12-24) to use real text, with separate items for each form:

| Form | Source (`taigi-corpus`) | Drawn from |
|---|---|---|
| `HAN` | News of Taigi TV | 1,539 reports since July 2026 |
| `HL` | BONG Pò | 1,816 articles with full text since 2015 |
| `TL` | POJ articles of Iûnn Ún-giân's corpus of written Taiwanese (2005) | 417 articles since 2000 with a suitable clause |

- **Drawing** (`corpus/draw.py`): a fixed random seed, one clause per article, 5–20 syllables, no punctuation, digits or English.
  110 sentences are drawn per form and used from the top until there are 60.
- **Skipped**: unfinished sentences, personal and foreign names, readings that cannot be settled, mere onomatopoeia, apparent
  misprints, column titles that recur in every issue. Every skipped sentence and its reason is in `sets/c2/source.txt`, decided
  before any input method was run. `corpus/drawn.py` checks that each drawn sentence is either used or has a reason.
- **`TL` was replaced once.** Its items first came from New Taipei City's 900 example sentences and from primary school textbooks.
  Only after all four systems had run did it turn out that TaigiKeyboard's word counts were made from these two, among others:
  it was being tested on sentences it had learned from. Those results were discarded and never published. The new `TL` uses a
  source that it did not count, and no sentence that shares 5 syllables in a row with the romanized texts that it did (`COUNTED`
  and `OVERLAP` in `corpus/draw.py`). The sources of `HAN` and `HL` are not among those it counted, so their items stayed; but it
  used the LKK word list on BONG Pò's site to decide which words Han-Lo romanizes, which helps it in `HL`.
- **Transcribing `TL`**: the text is in POJ and is turned into TL by a program; its word boundaries and hyphens are kept.
- **The printed tones count.** Where the text prints a tone that kautian does not have (`siau-kik`, `m̄-kú`, `sīm-tsí`, `niâ` in
  Han-Lo), kautian's tone in the output is wrong, even when no tones are typed. Accepting it would change only `tl-14`:
  TaigiKeyboard would gain one sentence both whole and word by word, MOE one word by word. This too was found after the run, and
  the results stand.
- **Overlap with the counted texts**: the check of 5 syllables was made for `TL` only. By the same measure 9 sentences of `HAN`
  and 13 of `HL` contain a passage that it counted, mostly set phrases. TaigiKeyboard does no better on them (no tones, whole
  sentences: `HAN` 4/9 against 21/51, `HL` 5/13 against 14/47). The taigi-typing articles, which it also counted, were not part
  of the check when drawing; a check afterwards found no overlap.
- **The standard answer is the text, to the letter.** A model annotated readings and word boundaries after kautian, and a program
  checks that the words add up to exactly the text. For `TL` the reading is the text; its Hanji come from a model and are only
  shown beside it.
- **Spellings accepted in Hanji**: the characters of the text, those that kautian recommends or lists as variants for the same
  entry, and what Taigi TV itself writes both ways: 个/個, and 佇/咧 (read `tī`).
- **Spellings accepted in Han-Lo**: the author's own, and the rule of §4. A mix within one word (`niáu鼠`) is right too, but only
  with the author's own boundaries: where the author has 看著, the output 看--tio̍h is a wrong word. This is stricter than "words
  right" in §7.2, which was noticed only in a review after the run. Accepting it would give TaigiKeyboard 0–2 more sentences in
  each of its four conditions. As only TaigiKeyboard writes Han-Lo, no comparison is affected, so the results stand.
- **Proofreading**: Opus and Sonnet checked independently, without seeing each other or any output. They rejected 5 sentences; the
  annotating model replaced another 2 that both had passed (one unfinished, one with a reading that cannot be settled). Each was
  replaced by the next on the list, which was proofread again. The remarks are in `sets/c2/proof-a.jsonl` and `proof-b.jsonl`.
- **`c2` is not blind**: no protocol was registered first. The text has long been public, and the input methods may have learned
  from it. That holds most of all for BONG Pò (tsbp), which is training data of taigi-segmenter (§3) and may help TaigiKeyboard in
  Han-Lo.
- The three forms have different sentences, so scores cannot be compared between forms.

## 6. Running

### 6.1 Drivers for three platforms (verified: taigikeyboard has most of them)

| Platform | Sending keys | Text field | Existing program (`taigikeyboard/e2e/drivers/`) |
|---|---|---|---|
| macOS | CGEvent | AppKit `NSTextView` | `macos/soak_host.swift`, which can already switch input sources by id |
| Windows | `SendInput` | WPF `TextBox` (TSF) | `windows/soak.py`, `soak_host.ps1` |
| Linux | uinput virtual keyboard | GTK 3 | `linux/uinput.py`, `host.py`, `soak.py`; GNOME with IBus, KDE with Fcitx5 |

They serve only TaigiKeyboard now. Five actions have to be separated out so that any input method can use them: list, switch,
clear, send keys, read back. The programs above that, for running and scoring, are shared by the three platforms.

Before every key it is confirmed that the text field is in front. The computer cannot be used meanwhile.

### 6.2 Keys follow from the reading

- The canonical reading is TL with tone digits; each input method's system file turns it into its own keys: TL, POJ, Telex or
  Taiwanese phonetic symbols. Where there are several, its default is used.
- Nothing is typed between syllables, and `--` before a neutral tone. If an input method cannot do without a separator, it goes
  into `separators` in the system file, and `scores.md` says so. At present that is only FHL with toned romanization, with `-`.
- Tones 1 and 4 are not typed, as people do.

| Condition | `TL` | `HAN` | `HL` |
|---|---|---|---|
| Without tones | **Main** | **Main** | **Main** |
| With tones | Not counted | Secondary | Secondary |

With tones, the keys of romanized text are nearly the answer. That tests only where tone marks and hyphens go, not conversion, and
FHL even needs the hyphens typed. So the condition is not a valid measure, and the page leaves it out (decided by the maintainer on
2026-12-24, after its results had been seen). The runs and their scores stay in `results/`.

### 6.3 Whole sentences and word by word are kept apart

- **Whole sentences**: confirmed once, after the whole sentence is typed.
- **Word by word** (`--by-word`): one word of the standard answer at a time, each confirmed with its first candidate, with none
  of the earlier words in the text field. An input method may still remember what was confirmed earlier in the sentence. This
  gives the right word boundaries away, so it **must not be compared with whole sentences**: every input method runs both, and
  each has a table of its own. The program puts a space between two romanized words, as a person would.
- Word by word was added on 2026-12-24, after the results of whole sentences had been seen, because FHL only looks words up.

### 6.4 Rules for a run

**Two ways to run, in separate tables** (since 2026-12-24)

- **Calling the engine** (`runner/engine.py`), for every input method whose engine can be called from outside; no source code is
  needed. Every sentence gets a new process and an empty folder. TaigiKeyboard types each sentence as macOS, as Windows and as
  Linux, and the results are refused if any sentence differs. The installed input methods are not touched. For MOE, the
  `TailoEngine.framework` inside the installed app is called, and the process may neither read nor write the person's own
  learning data. FHL's engine is part of its main program, so the app is copied to `build/` and signed again;
  `runner/engines/taigihakka` is loaded into it and hands keys straight to its input controller. Its files go to a home folder
  that is empty for each sentence, and it may not write to the person's `~/Library`, use the system's preferences service or
  connect to the network.
- **Real typing** (`runner/run.py`), only for input methods whose engine cannot be called. The rules below about windows, learning
  and waiting apply to this one.
- How the two were compared: five Han-Lo sentences that had been read back from real typing in the installed version were
  identical with the engine in output, keys and number of confirmations (`Engine` in `tests/test_runner.py`). No such comparison
  was made for Hanji or romanization, nor for MOE's three settings.

- Only the output form is changed; everything else stays at its default, and all of it is recorded. Settings that do not affect
  conversion, such as when to check for updates, may be changed and are recorded too.
- **Learning** is switched off where possible. TaigiKeyboard has no switch for it, so it runs on an empty dictionary; before each
  sentence the input source is switched away and back and all it has learned is erased. The input method is stopped only at the
  beginning and the end of a run. macOS counts every stop as a crash for as long as the person is logged in: on 2026-12-24, at the
  tenth, all open apps disabled it at once. So the runner stops it at most 6 times after a start of the computer, and then asks
  for a restart.
- Before a run the person's dictionary is moved beside its folder and the settings are copied; both are put back and checked at
  the end. After an interruption, `--restore` puts them back; data added meanwhile is renamed and kept, not deleted.
- The confirm key is pressed only after the whole sentence, until nothing composes any more, always with the first candidate.
  `presses` records how often.
- The confirm key waits until the text has not changed for 500 ms; the text is read after another 200 ms without change, and for
  one sentence in ten after 500 ms as a check. If even one differs, everything of that input method is run again with 500 ms.
- Two sentences that are not in the set are typed first. If nothing is converted, the run stops; if the expected script is
  missing, there is a warning and the output is recorded.
- Every run writes `out.tsv`, `meta.json` (system, version, settings, hash of the set), `times.tsv` and `manifest.sha256`.

**Two controls tell faults of the tools from faults of an input method**

- The same items typed with a plain English keyboard must read back exactly as the keys.
- TaigiKeyboard shares one engine across the three platforms, so with the same version and settings the output must be the same.
  `runner/engine.py` checks every sentence.

Platforms are not ranked against each other; each has a table of its own.

### 6.5 The input methods

| Input method | Win | mac | Linux | Forms | Status |
|---|:-:|:-:|:-:|---|---|
| TaigiKeyboard | ✓ | ✓ | ✓ | TL, HAN, HL | Han-Lo has to be switched on |
| rime-phah-taibun | ✓ | ✓ | ✓ | TL, HL | Its description lists Han-Lo and romanized output and whole sentences; macOS is best effort |
| rime-hokkien | ✓ | ✓ | ✓ | To be verified | Its description says all platforms, beta |
| MOE TaiwaneseTaigi | ✓ | ✓ | ? | TL, HAN | Tested 1.7.0 (signed 2026-09-05); whole sentences, no Han-Lo |
| FHL Taigi-Hakka IME | ? | ✓ | ? | TL, HAN | Tested 3.5.0 (signed 2021-11-29); looks words up, so word by word is what matters |
| fcitx5-tamsui | | | ✓ | TL, HAN | Candidates, by its description; probably word by word |
| Tâi-gí Telex | | ✓ | | TL | Needs tones, so only in the condition with tones |
| Khíín | ? | ? | | To be verified | The installation chapter is still a TODO; there may be nothing to install |
| Pelican (taigi-segmenter) | | | | HAN, HL | Not an input method; in the table of engines |

**MOE's settings** (verified in the program files of 1.7.0): automatic spaces and "word mode" are both on by default. Word mode
takes each syllable as a word of its own where it can, which hurts whole sentences. So a second run has word mode off, and both
are shown. This was decided after five trial sentences (not in `c1`) and before running `c1`.

**FHL's settings and behaviour** (verified in the dictionary of 3.5.0 and by calling it)

- It looks the whole string of keys up as one entry and finds no word boundaries. A sentence is converted only if it happens to be
  an entry (`guabehkhi` → 我欲去); otherwise the letters stay as they are. That is why it scores nearly 0 on whole sentences in
  Hanji and without tones.
- A single syllable without a tone finds only characters of tones 1 and 4: `bo` does not find 無. Words of several syllables have
  to be typed entirely without tones, because a tone digit makes it convert syllable by syllable on the spot. No single way of
  typing suits both, so word by word in Hanji it is at a disadvantage in either condition.
- In romanization with tones, it needs `-` between syllables to write tone marks. This separator was added after the first run of
  `c1`, whose results for it made no sense; these two groups of `c1` were run again. With tones and hyphens the keys are nearly the
  answer, so a high score there says nothing about conversion.
- For romanization, "all romanized" is on and romanized candidates come first; otherwise Hanji are mixed in. Decided after trial
  sentences (not in `c1`) and before running `c1`. Everything else is at its default. It has no Han-Lo output. Its authors were
  not asked to confirm the settings; corrections are welcome.

## 7. Scoring

### 7.1 Before comparing

- Everything becomes NFC, POJ becomes TL, and capitals do not count.
- Variant characters are folded after kautian, **only within the same entry and reading**, and 臺/台 besides.
- **Other readings**: without tones, romanization in `TL` and `HL` may be any reading that kautian lists for the same entry, if the
  keys are the same and only the tones differ. A rough scan finds about 200 such groups, for example 檔案 `tóng-àn`/`tòng-àn`.
- `HL` follows §4: words that are "either" are accepted in both scripts.

**Spaces, hyphens, neutral tones**

| Case | Treatment | Example |
|---|---|---|
| A space or single `-` between Hanji and romanization | Ignored | `風颱 beh 來` = `風颱beh來` |
| A space or `-` between romanized syllables | Only whether there is a boundary; which of the two is counted under "hyphenation" | `hong thai` = `hong-thai` |
| Nothing between romanized syllables | Split by tone marks and the table of legal syllables; wrong if there is more than one way, and such sentences are counted | `tsian` ≠ `tsi-an` |
| The `--` of a neutral tone in `TL` | Required | `lâi ah` ≠ `lâi--ah` |
| The `--` of a neutral tone in `HL` and `HAN` | Ignored in the main measure, required in the strict one | `來ah` = `來--ah`; `來--矣` = `來矣` |

### 7.2 Main measure: whole sentences right

A sentence is right only if all of it is. `c1` also has the mean over its 12 categories, `c2` over its sources. Every form has two
columns:

- **Standard**: matches the standard answer, folded as above. This is what ranks.
- **Standard and other right answers**: also the `alts` recorded before freezing, and output graded A or B in §7.3.

| Form | What "right" means |
|---|---|
| `TL` | Letters, tone and neutral tone of every syllable |
| `HAN` | Every Hanji, after folding variants |
| `HL`, words right | Every word, in Hanji or romanization |
| `HL`, words and script right | The same, in a script that §4 accepts; shown beside the authors' own rate |

### 7.3 Secondary measures

- **Strict accuracy**: nothing is folded; `HL` accepts only the authors' usual script.
- **Error rate**: in Hanji for `HAN`; in syllables for `TL`, with wrong letters apart from wrong tones; for `HL`, one Hanji or one
  romanized syllable is a unit. The page shows it as character accuracy, 100% minus this rate.
- **Errors in `HL`**: the wrong word, or the right word in the wrong script. They call for different improvements, so they are
  always separated.
- **Hyphenation in `TL`**: whether hyphens and spaces are in the right places.
- **Blind grading**: judges see only the standard answer and the output, and grade every error A (the same words written
  otherwise), B (other words that make sense) or C (wrong). People grade 200 first; a language model may do the rest only if its
  Cohen's κ with them reaches 0.8. A wrong script in `HL` cannot be overruled this way.
- Groups: category, length, route, and whether there are words that kautian lacks.

### 7.4 Statistics

- Single proportions have Wilson 95% intervals; differences have a paired bootstrap of 10,000 rounds with a fixed seed.
- Pairs are compared with the exact McNemar test, with Holm's correction within the same platform, form, tones and way of
  confirming. More input methods mean more pairs to correct for (four make 6), so a difference that was significant may cease to
  be. With p ≥ 0.05 the report says "no significant difference".

### 7.5 Performance

`runner/engine.py --performance`: one process types the whole set in Hanji without tones, and keeps what it learns. One input
method runs at a time, 3 times over. The results are in `performance.json`. The older `resources.json` (5 times, fewer measures)
stays as a record, and the page no longer uses it.

- **Time per key**: from sending a key until the composed text is there. All keys of the 3 rounds together give the median, the
  95th and 99th percentiles and the slowest key.
- **Length of the sentence**: the median time of the nth key, for as long as a third of the sentences go on. The page shows the nth key as the
  time it takes to type n keys at 200 a minute, as for memory below. FHL does not convert
  whole sentences and is left out.
- **Start**: from starting the process until the first word is converted; the median of 15 starts, after one that fills the disk
  cache. All start through `sandbox-exec`. FHL's engine cannot be separated, so its whole app starts, while the others are engines
  only; its number is too high for that reason.
- **Memory**: macOS's physical footprint, which is what Activity Monitor calls Memory, taken after every sentence. Dictionaries
  mapped straight from a file are not in it. The page shows it over time: the keys up to that sentence, at 200 keys a minute (40
  words of five letters). Nobody typed for that long; the keys were sent at full speed, and the time is computed.
- **CPU time**: the process's user and system time while typing, divided by the number of keys.
- **Installed size**: all files inside the installed app. TaigiKeyboard's contains four fonts of about 41 MB.
  Recorded, but not on the page, because it says nothing about typing (decided by the maintainer on 2026-12-24).
- **What is different for FHL**: a whole sentence would not make it look anything up, so it types word by word and the confirm key
  is counted. Its engine and candidate window cannot be separated, so its numbers include laying the window out, though not
  showing it. Its other keys only append a letter, which is why its median time is close to 0.
- **Limits**: for the others only the engine is measured, without the candidate window and the system's input method framework,
  so the numbers are below those of the installed input methods. Numbers of different computers cannot be compared.

### 7.6 Candidates and dictionaries (`w1`)

`runner/words.py` asks the same engines for single words: is the word among the candidates, and in which place? Only the Hanji
counts, and 臺 is 台. Every word is asked for once without tones and once with them. Nothing is confirmed, so nothing is learned.
The settings are those of the Hanji items.

| Chart | Content |
|---|---|
| Candidate accuracy | The 635 words of all 180 sentences of `c2`: how many are among the first 1, 5 and 10 candidates (top-K accuracy), with Wilson 95% intervals |
| Dictionary size | Different pairs of word and reading in the dictionary that each input method ships, by the number of syllables. TaigiKeyboard's has every source on; by default 71,749 of them are, and all other charts use the default. MOE's is read from `tailo.tab`, whose header states 57,127 entries, of which 57,124 were read. FHL's is the Taiwanese `Talmage.db` only, without the Hakka `Hakka.db` |

The measures are customary for input methods. Top-1, 5 and 10 accuracy are in table 3 of [Open Vocabulary Learning for Neural
Chinese Pinyin IME](https://arxiv.org/pdf/1811.04352), but there per run of Hanji and here per word. Whole-sentence accuracy and
character error rate are those of [AJIMEE-Bench](https://github.com/azooKey/AJIMEE-Bench) (Acc@1, CER).

[KySS](https://aclanthology.org/I13-1170/), a score of the keys spent on choosing, is not used. It assumes that every character
can be chosen in the end. FHL cannot convert a sentence part by part, and in a trial the others could not reach a few characters
either, so scoring them would have needed rules of our own.

When reading them:

- More entries do not mean more use: FHL's dictionary is twice MOE's, yet it lacks everyday words more often.
- Without tones, FHL does not list single syllables that have a tone mark (`lang` does not give 人, `lang5` does); with tones, it
  gives one result and no candidates.

## 8. Fairness

TaigiKeyboard and this benchmark have the same maintainer. Therefore:

- The protocol is registered before a run, and any change states when it was made and which results had been seen by then.
- The standard answers of `c1` rest only on kautian and the counts from tsbp; those of `c2` are the published text, with spellings
  accepted after kautian. Neither uses TaigiKeyboard's `dictionary.csv`.
- No input method is run on the sentences while they are proofread, and none is removed for being too hard or too easy.
- TaigiKeyboard is tested at the latest `main`, not a public release (decided by the maintainer on 2026-12-24, before any result
  was seen). The others are tested as released, so reports have to name `main` and the commit.
- MOE's settings were chosen by this project, without confirmation from its authors; corrections are welcome.
- Builds are release builds from a clean checkout. The commit is in `systems/taigikeyboard.json` and in the `meta.json` of every
  run.
- Other authors can point out wrong settings and ask for another run. A mistake in a standard answer is corrected in public, and
  all systems are scored again.

## 9. Where things are

A repository of its own, `taigikeyboard/benchmark`, not inside one that is tested. The repository is in English; the Taiwanese in
it is data: the sets, examples, and the text of the page.

**The public page**: `https://taigikeyboard.tw/benchmark/` (settled 2026-12-24), published by a GitHub Pages workflow like
Pelican's.

- `page/build.py` makes a static page from `results/`, without JavaScript. Before publishing, `.github/workflows/pages.yml` checks
  the hashes of the sets and computes the scores again from the raw output; if they differ, nothing is published.
- The page and the sets became public together after the first real run of `c1` (2026-12-24). Since then `c1` can only serve
  development (§5.5). `c2` is real text and not blind (§5.6); a later blind set has to be made anew.
- The page is a single one of charts, in Taiwanese, in the dark style of Bloomberg's story on satellite data of the Ganges: a
  charcoal ground, a large bold white title in the middle, hairlines, red against teal, with violet and yellow for the other two,
  and dark tooltips. It has no explanations; numbers appear when the pointer or the keyboard is on a chart (decided by the
  maintainer on 2026-12-24). The test data at the bottom starts folded. It lists every sentence with what each input method wrote,
  the same outputs together, after ime-benchmark-system's "Outputs sentence by sentence". That the maintainer is the same, and
  where the items come from, is stated in the README and here (§8, §5.4).

```
ANNOTATION.md  the proofreading guide
corpus/        rule table, automatic checks, the three forms
sets/          c1  c2  w1  tryout
runner/        engine  words  run  and what they share
systems/       a file per input method: source id, engine, keys, confirm key, output forms, settings
score/         scoring and the report
results/       c1  c2  w1
page/          the public page
```

The programs use Python's standard library. The windows are in Swift, PowerShell and GTK. The drivers were copied from
taigikeyboard and are maintained apart: there they look for bugs, here they have to stay frozen.

## 10. Phases

| # | Content | Done when |
|---|---|---|
| 0 | Trial: every input method on every platform by hand: can it be installed, switched to, stopped from learning; whole sentences or words? | §6.5 has no "to be verified" |
| 1 ✓ | Han-Lo rule table; the 60 sentences of `c1` | 95% of the words are in kautian (475/501); the thresholds of §4 are settled on held-out articles of tsbp |
| 2 ✓ | Scoring | All handmade right and wrong examples are judged correctly, every row of §7.1 included |
| 3 | The macOS runner and a development set of 240 sentences | The English keyboard reads back 100%; the same input method gives the same results twice |
| 4 | The Windows and Linux runners | The same, and every difference of TaigiKeyboard between platforms is explained |
| 5 | Register `PROTOCOL.md`, freeze `c1`, publish its hash | The hash is public |
| 6 | The real run, scores, report, publication | Every number can be computed from the raw output |

## 11. To be decided

1. **Accents?** Suggestion: `c1` uses only kautian's main reading. The other readings it lists, such as `kuainn`/`kuinn` for 關,
   are left for a later test of accents.
