# Results

Set `c1`, 60 sentences, SHA-256 of `rows.jsonl` `69fd8a857dd50517b6036e14c6c7e3c33047002dc6573c486fe1d3e96cd0d843`. In brackets: 95% intervals.

## engine, HAN, without tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 21.7% (13.1%–33.6%) | 21.7% | 21.7% | 19.8% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 8.3% (3.6%–18.1%) | 8.3% | 8.3% | 30.9% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 99.9% |
| MOE TaiwaneseTaigi 1.7.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 53.5% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 13 only in the latter, difference -21.7% (-31.7% to -11.7%), p = 0.00146

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 0 only in the latter, difference +0.0% (+0.0% to +0.0%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 5 only in the latter, difference -8.3% (-15.0% to -1.7%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 13 sentences right only in the former, 0 only in the latter, difference +21.7% (+11.7% to +31.7%), p = 0.00146

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 9 sentences right only in the former, 1 only in the latter, difference +13.3% (+5.0% to +23.3%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 5 only in the latter, difference -8.3% (-15.0% to -1.7%), no significant difference

## engine, HAN, without tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 21.7% (13.1%–33.6%) | 21.7% | 21.7% | 14.1% |
| MOE TaiwaneseTaigi 1.7.0 | 18.3% (10.6%–29.9%) | 18.3% | 18.3% | 17.2% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 18.3% (10.6%–29.9%) | 18.3% | 18.3% | 17.1% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 51.3% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 13 only in the latter, difference -21.7% (-31.7% to -11.7%), p = 0.00146

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 11 only in the latter, difference -18.3% (-28.3% to -10.0%), p = 0.00488

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 11 only in the latter, difference -18.3% (-28.3% to -10.0%), p = 0.00488

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 5 sentences right only in the former, 3 only in the latter, difference +3.3% (-5.0% to +13.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 5 sentences right only in the former, 3 only in the latter, difference +3.3% (-5.0% to +13.3%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 0 only in the latter, difference +0.0% (+0.0% to +0.0%), no significant difference

## engine, HAN, with tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 40.0% (28.6%–52.6%) | 40.0% | 38.3% | 8.3% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 25.0% (15.8%–37.2%) | 25.0% | 25.0% | 9.9% |
| MOE TaiwaneseTaigi 1.7.0 | 5.0% (1.7%–13.7%) | 5.0% | 5.0% | 25.8% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 75.2% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 24 only in the latter, difference -40.0% (-51.7% to -28.3%), p = 7.15e-07

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 3 only in the latter, difference -5.0% (-11.7% to +0.0%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 15 only in the latter, difference -25.0% (-36.7% to -15.0%), p = 0.000244

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 23 sentences right only in the former, 2 only in the latter, difference +35.0% (+21.7% to +48.3%), p = 9.72e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 17 sentences right only in the former, 8 only in the latter, difference +15.0% (-1.7% to +31.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 1 sentences right only in the former, 13 only in the latter, difference -20.0% (-31.7% to -8.3%), p = 0.00549

## engine, HAN, with tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 43.3% (31.6%–55.9%) | 43.3% | 41.7% | 6.4% |
| MOE TaiwaneseTaigi 1.7.0 | 41.7% (30.1%–54.3%) | 41.7% | 41.7% | 6.8% |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 30.0% (19.9%–42.5%) | 30.0% | 26.7% | 9.1% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 59.6% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 18 only in the latter, difference -30.0% (-41.7% to -18.3%), p = 3.05e-05

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 25 only in the latter, difference -41.7% (-53.3% to -30.0%), p = 2.98e-07

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 26 only in the latter, difference -43.3% (-56.7% to -30.0%), p = 1.79e-07

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 6 sentences right only in the former, 13 only in the latter, difference -11.7% (-25.0% to +1.7%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 6 sentences right only in the former, 14 only in the latter, difference -13.3% (-26.7% to +1.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 1 only in the latter, difference -1.7% (-5.0% to +0.0%), no significant difference

## engine, HL, without tones, whole sentences

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 20.0% (11.8%–31.8%) | 20.0% (11.8%–31.8%) | 21.7% | 20.0% | 19.0% | 1.4% | 0 |

## engine, HL, without tones, word by word

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 20.0% (11.8%–31.8%) | 20.0% (11.8%–31.8%) | 20.0% | 20.0% | 14.0% | 1.1% | 0 |

## engine, HL, with tones, whole sentences

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 46.7% (34.6%–59.1%) | 30.0% (19.9%–42.5%) | 46.7% | 28.3% | 7.2% | 2.7% | 0 |

## engine, HL, with tones, word by word

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 38.3% (27.1%–51.0%) | 26.7% (17.1%–39.0%) | 38.3% | 25.0% | 8.0% | 1.9% | 0 |

## engine, TL, without tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 21.7% (13.1%–33.6%) | 23.3% | 15.0% | 17.1% | 3.0% | 14.1% | 97.0% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 10.0% (4.7%–20.1%) | 10.0% | 8.3% | 26.6% | 6.6% | 19.9% | 98.7% | 0 |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 99.5% | 99.1% | 0.4% | – | 60 |
| MOE TaiwaneseTaigi 1.7.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 44.1% | 12.1% | 32.0% | – | 0 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 13 only in the latter, difference -21.7% (-31.7% to -11.7%), p = 0.00146

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 0 only in the latter, difference +0.0% (+0.0% to +0.0%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 6 only in the latter, difference -10.0% (-18.3% to -3.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 13 sentences right only in the former, 0 only in the latter, difference +21.7% (+11.7% to +31.7%), p = 0.00146

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 9 sentences right only in the former, 2 only in the latter, difference +11.7% (+1.7% to +21.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 6 only in the latter, difference -10.0% (-18.3% to -3.3%), no significant difference

## engine, TL, without tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 30.0% (19.9%–42.5%) | 30.0% | 28.3% | 13.7% | 1.6% | 12.1% | 99.5% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 28.3% (18.5%–40.8%) | 28.3% | 26.7% | 14.1% | 1.9% | 12.2% | 99.5% | 0 |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 23.3% (14.4%–35.4%) | 23.3% | 18.3% | 11.1% | 0.8% | 10.3% | 98.0% | 0 |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 44.8% | 6.6% | 38.1% | – | 6 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 14 only in the latter, difference -23.3% (-35.0% to -13.3%), p = 0.000488

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 17 only in the latter, difference -28.3% (-40.0% to -18.3%), p = 7.63e-05

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 18 only in the latter, difference -30.0% (-41.7% to -18.3%), p = 4.58e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 6 sentences right only in the former, 9 only in the latter, difference -5.0% (-18.3% to +6.7%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 5 sentences right only in the former, 9 only in the latter, difference -6.7% (-18.3% to +5.0%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 1 only in the latter, difference -1.7% (-5.0% to +0.0%), no significant difference

## engine, TL, with tones, whole sentences

FHL Taigi-Hakka IME had `-` typed between syllables, unlike the others; the keys are nearly the answer, so this says nothing about conversion.

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| FHL Taigi-Hakka IME 3.5.0 | 91.7% (81.9%–96.4%) | 91.7% | 0.0% | 0.7% | 0.0% | 0.7% | 36.4% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 71.7% (59.2%–81.5%) | 71.7% | 38.3% | 3.0% | 0.8% | 2.2% | 93.6% | 0 |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 63.3% (50.7%–74.4%) | 63.3% | 38.3% | 3.7% | 0.0% | 3.7% | 95.1% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 36.7% (25.6%–49.3%) | 36.7% | 0.0% | 9.1% | 4.1% | 5.0% | 74.1% | 0 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 22 sentences right only in the former, 5 only in the latter, difference +28.3% (+13.3% to +43.3%), p = 0.00605

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 33 sentences right only in the former, 0 only in the latter, difference +55.0% (+41.7% to +66.7%), p = 1.4e-09

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 13 sentences right only in the former, 1 only in the latter, difference +20.0% (+10.0% to +31.7%), p = 0.00605

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 23 sentences right only in the former, 7 only in the latter, difference +26.7% (+10.0% to +43.3%), p = 0.0104

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 9 sentences right only in the former, 14 only in the latter, difference -8.3% (-23.3% to +6.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 2 sentences right only in the former, 23 only in the latter, difference -35.0% (-48.3% to -21.7%), p = 9.72e-05

## engine, TL, with tones, word by word

FHL Taigi-Hakka IME had `-` typed between syllables, unlike the others; the keys are nearly the answer, so this says nothing about conversion.

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| FHL Taigi-Hakka IME 3.5.0 | 91.7% (81.9%–96.4%) | 91.7% | 91.7% | 0.7% | 0.0% | 0.7% | 100.0% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 86.7% (75.8%–93.1%) | 86.7% | 71.7% | 1.1% | 0.0% | 1.1% | 98.1% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 85.0% (73.9%–91.9%) | 85.0% | 71.7% | 1.2% | 0.0% | 1.2% | 98.2% | 0 |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 58.3% (45.7%–69.9%) | 58.3% | 38.3% | 4.2% | 0.0% | 4.2% | 95.8% | 0 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 24 sentences right only in the former, 4 only in the latter, difference +33.3% (+18.3% to +48.3%), p = 0.00108

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 6 sentences right only in the former, 2 only in the latter, difference +6.7% (-1.7% to +15.0%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 5 sentences right only in the former, 2 only in the latter, difference +5.0% (-3.3% to +13.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 4 sentences right only in the former, 20 only in the latter, difference -26.7% (-40.0% to -11.7%), p = 0.00618

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 3 sentences right only in the former, 20 only in the latter, difference -28.3% (-41.7% to -13.3%), p = 0.00244

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 1 only in the latter, difference -1.7% (-5.0% to +0.0%), no significant difference
