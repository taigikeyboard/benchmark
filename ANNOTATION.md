# Proofreading guide

For the two proofreaders, both language models. The only authorities are the Ministry of Education's dictionary of
Taiwanese (`kautian` below) and the feel of the language that its speakers have. Neither the output nor the dictionary of
any input method is looked at.

Check four things in every sentence:

1. **Naturalness**: would a Taiwanese speaker say it? Rewrite what is Mandarin put over word for word. The meaning has to
   match the Mandarin, not every word.
2. **Hanji**: use the characters that kautian recommends. For a word that it lacks, write the common characters and say so.
3. **Reading**: Tâi-lô, in citation tones, without tone sandhi. Where kautian gives more than one reading, take the first.
   A neutral tone starts with `--`, after kautian's entries and examples.
4. **Word boundaries**: the unit is a kautian entry; the syllables of a word are joined with `-`.

Besides, when the same letters, tones aside, can also be read as **another sentence that makes sense**, put it in `alts`.

`corpus/rules/script.tsv` decides what Han-Lo writes in romanization; the proofreaders leave that alone.

## Output

JSON Lines, one line per sentence, with or without a remark:

```json
{"n": 1, "verdict": "ok|fix|reject", "words": "the whole corrected sentence, in the format of the input", "alts": [], "note": "the reason, briefly"}
```

Fill in `words` only for `fix`. `reject` means that the whole sentence has to be written anew. When in doubt, write `fix` and
say why in `note`; let nothing pass in silence.

## c2: the published text

The sentences of `c2` come from published text. **The text is the standard answer and is never changed**, so rules 1 and 2 do
not apply. Check only:

1. **Reading**: how the Hanji of the Hanji and Han-Lo sentences are read (rule 3). When the reading cannot be settled, and the
   letters differ even without tones, write `reject`.
2. **Word boundaries**: rule 4. Romanized sentences keep the hyphens of the text.
3. **Romanization inside Han-Lo**: is the Hanji given for it the right one?
4. **`alts`**: another sentence that makes sense and has the same letters, tones and word boundaries aside, written in the
   same form.
5. **The text itself**: `reject` what is unfinished, misprinted or makes no sense.

The sentences that were skipped, and why, are in the `#-` lines of `sets/c2/source.txt`. That was decided before the output of
any input method was seen.
