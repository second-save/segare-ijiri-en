# Shortening brief - Segare Ijiri script

The English for some dialogue strings is a little too long for the space the Japanese left on the disc.
Your file `work/tr/shorten_NN` has one string per line: `addr<TAB>max<TAB>japanese<TAB>current english`.
Rewrite each English string to at most `max` characters, counting each `{xx}` code as ONE character
(spaces and punctuation count). Keep the meaning and the joke; cut filler words first ("just", "really",
"you know"), then use shorter synonyms; contractions help. Keep every `{xx}` code exactly (same order;
`{01}` is a line break - you may move line breaks, but keep lines at most 16 letters). Keep names per
glossary.md (Sonny, Mom). Symbols 鳩 (heart), 感 (!!), 擬 (!?) count as one character each.
Read docs/script-brief.md for tone. Context: the full script is text/script.tsv (read nearby rows if needed).

Write `work/tr/short_NN.tsv`: `addr<TAB>new english` for every line of your file, nothing else.
Then run `python3 -X utf8 tools/check_script.py work/tr/short_NN.tsv` and fix what it reports, and make sure
no line exceeds its max. You may write only that file. Final message: count done, any you could not shorten.
