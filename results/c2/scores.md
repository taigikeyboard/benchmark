# Results

Set `c2`, 60 sentences per form, SHA-256 of `rows.jsonl` `561338af3aff77e1642ffce58a2ac552004846be4c2808fa9801e85fe7344040`. In brackets: 95% intervals.

## engine, HAN, without tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 41.7% (30.1%–54.3%) | 41.7% | 38.3% | 13.9% |
| MOE TaiwaneseTaigi 1.7.0 | 5.0% (1.7%–13.7%) | 5.0% | 5.0% | 55.4% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 3.3% (0.9%–11.4%) | 3.3% | 3.3% | 38.4% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 99.6% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 25 only in the latter, difference -41.7% (-55.0% to -30.0%), p = 3.58e-07

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 3 only in the latter, difference -5.0% (-11.7% to +0.0%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 2 only in the latter, difference -3.3% (-8.3% to +0.0%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 23 sentences right only in the former, 1 only in the latter, difference +36.7% (+23.3% to +50.0%), p = 1.19e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 23 sentences right only in the former, 0 only in the latter, difference +38.3% (+26.7% to +51.7%), p = 1.19e-06

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 3 sentences right only in the former, 2 only in the latter, difference +1.7% (-5.0% to +8.3%), no significant difference

## engine, HAN, without tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 45.0% (33.1%–57.5%) | 46.7% | 40.0% | 11.5% |
| MOE TaiwaneseTaigi 1.7.0 | 33.3% (22.7%–45.9%) | 33.3% | 33.3% | 19.0% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 33.3% (22.7%–45.9%) | 33.3% | 33.3% | 18.5% |
| FHL Taigi-Hakka IME 3.5.0 | 1.7% (0.3%–8.9%) | 1.7% | 1.7% | 44.8% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 26 only in the latter, difference -43.3% (-55.0% to -31.7%), p = 1.79e-07

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 19 only in the latter, difference -31.7% (-43.3% to -20.0%), p = 1.91e-05

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 19 only in the latter, difference -31.7% (-43.3% to -20.0%), p = 1.91e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 9 sentences right only in the former, 2 only in the latter, difference +11.7% (+1.7% to +21.7%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 9 sentences right only in the former, 2 only in the latter, difference +11.7% (+1.7% to +21.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 0 only in the latter, difference +0.0% (+0.0% to +0.0%), no significant difference

## engine, HAN, with tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 63.3% (50.7%–74.4%) | 63.3% | 60.0% | 5.7% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 43.3% (31.6%–55.9%) | 43.3% | 41.7% | 14.0% |
| MOE TaiwaneseTaigi 1.7.0 | 10.0% (4.7%–20.1%) | 10.0% | 10.0% | 31.6% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 78.3% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 38 only in the latter, difference -63.3% (-75.0% to -51.7%), p = 4.37e-11

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 6 only in the latter, difference -10.0% (-18.3% to -3.3%), p = 0.0338

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 26 only in the latter, difference -43.3% (-55.0% to -31.7%), p = 1.19e-07

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 34 sentences right only in the former, 2 only in the latter, difference +53.3% (+40.0% to +66.7%), p = 9.71e-08

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 17 sentences right only in the former, 5 only in the latter, difference +20.0% (+5.0% to +35.0%), p = 0.0338

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 20 only in the latter, difference -33.3% (-45.0% to -21.7%), p = 5.72e-06

## engine, HAN, with tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate |
|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 63.3% (50.7%–74.4%) | 63.3% | 55.0% | 5.7% |
| MOE TaiwaneseTaigi 1.7.0 | 60.0% (47.4%–71.4%) | 60.0% | 51.7% | 8.5% |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 60.0% (47.4%–71.4%) | 60.0% | 51.7% | 8.2% |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 68.9% |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 38 only in the latter, difference -63.3% (-75.0% to -51.7%), p = 4.37e-11

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 36 only in the latter, difference -60.0% (-71.7% to -48.3%), p = 1.46e-10

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 36 only in the latter, difference -60.0% (-71.7% to -48.3%), p = 1.46e-10

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 6 sentences right only in the former, 4 only in the latter, difference +3.3% (-6.7% to +13.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 6 sentences right only in the former, 4 only in the latter, difference +3.3% (-6.7% to +13.3%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 0 only in the latter, difference +0.0% (+0.0% to +0.0%), no significant difference

## engine, HL, without tones, whole sentences

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 31.7% (21.3%–44.2%) | 28.3% (18.5%–40.8%) | 31.7% | 18.3% | 16.7% | 2.4% | 0 |

## engine, HL, without tones, word by word

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 43.3% (31.6%–55.9%) | 40.0% (28.6%–52.6%) | 43.3% | 25.0% | 11.8% | 2.3% | 0 |

## engine, HL, with tones, whole sentences

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 68.3% (55.8%–78.7%) | 58.3% (45.7%–69.9%) | 68.3% | 41.7% | 5.3% | 2.8% | 0 |

## engine, HL, with tones, word by word

| Input method | Words right | Words and script right (authors: 96.5%) | Standard and other right answers | Strict | Wrong words | Right word, wrong script | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 70.0% (57.5%–80.1%) | 61.7% (49.0%–72.9%) | 70.0% | 43.3% | 4.7% | 2.6% | 0 |

## engine, TL, without tones, whole sentences

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 41.7% (30.1%–54.3%) | 41.7% | 30.0% | 16.9% | 2.7% | 14.2% | 90.8% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 21.7% (13.1%–33.6%) | 21.7% | 18.3% | 30.7% | 9.3% | 21.3% | 95.9% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 8.3% (3.6%–18.1%) | 8.3% | 3.3% | 40.2% | 8.7% | 31.6% | 87.5% | 0 |
| FHL Taigi-Hakka IME 3.5.0 | 0.0% (0.0%–6.0%) | 0.0% | 0.0% | 98.7% | 98.0% | 0.7% | – | 60 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 0 sentences right only in the former, 25 only in the latter, difference -41.7% (-53.3% to -30.0%), p = 3.58e-07

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 0 sentences right only in the former, 5 only in the latter, difference -8.3% (-16.7% to -1.7%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 13 only in the latter, difference -21.7% (-31.7% to -11.7%), p = 0.000977

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 21 sentences right only in the former, 1 only in the latter, difference +33.3% (+20.0% to +46.7%), p = 5.48e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 14 sentences right only in the former, 2 only in the latter, difference +20.0% (+8.3% to +31.7%), p = 0.0125

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 2 sentences right only in the former, 10 only in the latter, difference -13.3% (-25.0% to -3.3%), no significant difference

## engine, TL, without tones, word by word

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 40.0% (28.6%–52.6%) | 40.0% | 33.3% | 15.3% | 0.9% | 14.4% | 97.1% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 40.0% (28.6%–52.6%) | 40.0% | 31.7% | 18.2% | 3.1% | 15.1% | 95.8% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 36.7% (25.6%–49.3%) | 36.7% | 31.7% | 19.8% | 3.1% | 16.7% | 97.5% | 0 |
| FHL Taigi-Hakka IME 3.5.0 | 3.3% (0.9%–11.4%) | 3.3% | 3.3% | 49.1% | 10.4% | 38.7% | 100.0% | 10 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 1 sentences right only in the former, 23 only in the latter, difference -36.7% (-50.0% to -23.3%), p = 1.79e-05

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 1 sentences right only in the former, 21 only in the latter, difference -33.3% (-46.7% to -20.0%), p = 4.39e-05

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 1 sentences right only in the former, 23 only in the latter, difference -36.7% (-50.0% to -23.3%), p = 1.79e-05

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 8 sentences right only in the former, 6 only in the latter, difference +3.3% (-8.3% to +15.0%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 7 sentences right only in the former, 7 only in the latter, difference +0.0% (-11.7% to +11.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 2 only in the latter, difference -3.3% (-8.3% to +0.0%), no significant difference

## engine, TL, with tones, whole sentences

FHL Taigi-Hakka IME had `-` typed between syllables, unlike the others; the keys are nearly the answer, so this says nothing about conversion.

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| FHL Taigi-Hakka IME 3.5.0 | 91.7% (81.9%–96.4%) | 91.7% | 0.0% | 1.3% | 0.2% | 1.1% | 41.3% | 0 |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 78.3% (66.4%–86.9%) | 78.3% | 48.3% | 4.0% | 0.9% | 3.1% | 89.8% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 70.0% (57.5%–80.1%) | 70.0% | 38.3% | 6.2% | 2.7% | 3.6% | 88.7% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 63.3% (50.7%–74.4%) | 63.3% | 10.0% | 7.1% | 2.0% | 5.1% | 73.1% | 0 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 13 sentences right only in the former, 5 only in the latter, difference +13.3% (+0.0% to +26.7%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 21 sentences right only in the former, 4 only in the latter, difference +28.3% (+13.3% to +43.3%), p = 0.00546

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 16 sentences right only in the former, 3 only in the latter, difference +21.7% (+8.3% to +35.0%), p = 0.0221

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 14 sentences right only in the former, 5 only in the latter, difference +15.0% (+1.7% to +28.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 10 sentences right only in the former, 5 only in the latter, difference +8.3% (-3.3% to +21.7%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 6 sentences right only in the former, 10 only in the latter, difference -6.7% (-20.0% to +6.7%), no significant difference

## engine, TL, with tones, word by word

FHL Taigi-Hakka IME had `-` typed between syllables, unlike the others; the keys are nearly the answer, so this says nothing about conversion.

| Input method | Standard | Standard and other right answers | Strict | Error rate | Wrong letters | Wrong tones | Hyphenation | Sentences with syllables run together |
|---|---|---|---|---|---|---|---|---|
| FHL Taigi-Hakka IME 3.5.0 | 91.7% (81.9%–96.4%) | 91.7% | 91.7% | 1.3% | 0.2% | 1.1% | 100.0% | 0 |
| MOE TaiwaneseTaigi (word mode off) 1.7.0 | 83.3% (72.0%–90.7%) | 83.3% | 56.7% | 2.9% | 0.9% | 2.0% | 93.3% | 0 |
| MOE TaiwaneseTaigi 1.7.0 | 81.7% (70.1%–89.4%) | 81.7% | 56.7% | 3.1% | 0.9% | 2.2% | 92.6% | 0 |
| TaigiKeyboard 2026.12.1 (main cb857d80b) | 78.3% (66.4%–86.9%) | 78.3% | 51.7% | 3.1% | 0.0% | 3.1% | 92.9% | 0 |

FHL Taigi-Hakka IME 3.5.0 against TaigiKeyboard 2026.12.1 (main cb857d80b): 12 sentences right only in the former, 4 only in the latter, difference +13.3% (+0.0% to +26.7%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi 1.7.0: 11 sentences right only in the former, 5 only in the latter, difference +10.0% (-3.3% to +23.3%), no significant difference

FHL Taigi-Hakka IME 3.5.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 10 sentences right only in the former, 5 only in the latter, difference +8.3% (-3.3% to +20.0%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi 1.7.0: 5 sentences right only in the former, 7 only in the latter, difference -3.3% (-15.0% to +8.3%), no significant difference

TaigiKeyboard 2026.12.1 (main cb857d80b) against MOE TaiwaneseTaigi (word mode off) 1.7.0: 4 sentences right only in the former, 7 only in the latter, difference -5.0% (-15.0% to +5.0%), no significant difference

MOE TaiwaneseTaigi 1.7.0 against MOE TaiwaneseTaigi (word mode off) 1.7.0: 0 sentences right only in the former, 1 only in the latter, difference -1.7% (-5.0% to +0.0%), no significant difference
