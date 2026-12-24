"""The keys of a sentence, from its reading: TL letters without spaces or hyphens, `--` before a neutral tone,
and in the toned condition the tone digit, except for tones 1 and 4, which people do not type."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "corpus"))
import tl


def syllable_keys(key: str, *, toned: bool) -> str:
    neutral, letters, tone = key.startswith("--"), tl.bare(key), key[-1]
    return ("--" if neutral else "") + letters + (tone if toned and not neutral and tone not in "14" else "")


def typed(words: list[dict], *, toned: bool, separator: str = "") -> str:
    """`separator`: for an input method that needs a key between syllables; `--` is one already."""
    out = ""
    for syllable in (syllable_keys(s, toned=toned) for w in words for s in tl.syllables(w["tl"])):
        out += (separator if out and not syllable.startswith("--") else "") + syllable
    return out
