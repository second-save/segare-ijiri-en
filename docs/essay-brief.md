# Essay reel brief - Segare Ijiri (PS1)

You rework the English of the "essay" (さくぶん) menus: each stage has a prompt card, then 2-3 reels of word
pieces; the player picks one piece per reel and the pieces are shown joined as the result ("Cheerful / Bungee").
Many Japanese reels are syllable puns (えい/ちん/うん + り/こ/ち -> えいり, ちんこ, うんち), and the current English left them
as meaningless romaji ("Ei / Chin / Un" + "ri / ko / chi" -> "Eiri"). Make every reel work in English.
Do all the work yourself; no subagents, builds, emulators or commits. Edit only column 6 (english) of
`text/script.tsv`, only rows with addr < 800c818e (the stage menu records).

## Read first
`glossary.md`, `docs/decisions.md`, then the menu rows: `awk -F'\t' '$1 < "800c818e"' text/script.tsv`.
A record = the prompt (the row before a `Txx xx` row), the `Txx xx` id (never touch), then its reel pieces until
the next prompt. Reel boundaries: the control codes at the end of each piece.

## Rules
- Keep every `{xx}` control code exactly as in the current English, same place (end of the piece).
- `{05}` at the end of a piece = the next reel's piece follows on the SAME line, glued with no space.
  `{01}`/`{02}` = the next piece goes on a new line. The last reel ends with an extra code (`{11}{03}`...).
- Letters are drawn two per 16-px cell: a piece with an odd number of characters (before its codes) gets a space
  added at its end. So for a `{05}` piece: if a word break should follow, end it with a space and make the
  length even ("Sonny " is 6: good; "One " is 4: good); if the next piece glues onto it as one word, make it an
  even length with no space ("Po" + "op"). Today "Beauty{05}" + "and" shows "Beautyand", and
  "Sonny{05}" + ",{01}" shows "Sonny ,": fix those.
- The same reel positions must give the joke: if the Japanese makes a word with pick (2nd, 2nd), the English
  should make its joke with (2nd, 2nd) too. Rude/poop jokes are fine: the original has them (ちんこ, うんち).
- Short and natural; the result line must read as English. Names per glossary.
- Known reports to fix: "Whorse" and "Pr." (T03 white-horse prince pun), "Goha/Gouha/Banha" (T06: いち+ごは =
  いちご strawberry...), "Ei/Chin/Un + ri/ko/chi" (T09), "Un/Men/Chin + Dou/Ko/Chi + Kai/Sai/Talk" (T10),
  "Shin/Nin/Chin + Bou/Pou/Poko" (T11), "Se/O/Ho/-/I/Ra" (T15?), "Kyo/Cho/Sho" (T16?), "Ura" reel, "1 PM will end
  up how?" (T20), "Nan (IN)" (-> India), "Where am I" missing "...?" (800c7b5e), the T39 "Sonny/That
  Thing/Poop + , / about it / my friend" reel.

## Space
The text area is nearly full. Keep the total English length of the rows you touch no longer than now.
After editing run `.venv/bin/python tools/script_codec.py`; it must end with `ok (0 errors)`. If it reports
"out of text space", shorten something you changed.

## Report (final message, short)
Records changed, any joke you could not carry over, codec result.
