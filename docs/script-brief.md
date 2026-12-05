# Script translation brief - Segare Ijiri (PS1)

You translate the game's dialogue and menu strings (text/script.tsv) into English for a fan patch.
Work only on the batch named in your dispatch. Do the work yourself; do not dispatch subagents.

## The game
Segare Ijiri ("Sonny-poking", Enix 1999) is an absurdist toy: a giraffe Mom (ママ) and her son Sonny (せがれ, a
boy with a big yellow arrow for a head) in a surreal world of naked squatting men, poop, penguins and nonsense.
Mom talks to the player and to Sonny; lines end in ヨ/ネ/わ: casual, warm, a little smug. Menus and choices
are short. Tone: kids'-book simple, deadpan, silly. Natural spoken English; keep every joke and pun working in
English (rewrite rather than translate a pun literally). Onomatopoeia gets an English equivalent. No honorifics.
Names: `glossary.md` exactly (せがれ = Sonny, ママ = Mom). Read docs/decisions.md too.

## Input
`work/tr/batch_NN.txt` names a line range of `text/script.tsv` (columns: addr, block, kind, slot, japanese,
english). Read the rows; read a few rows before and after for context. Rows of one block (same `block` value) are
one scene's list: a prompt then its choices, or a sequence of lines. Skip rows of kind `ascii` or `bin`.

## Output
`work/tr/out_NN.tsv`: one line per string, `addr<TAB>english`. Nothing else in that file.

## Rules
- `{01}` is a line break; `{01}{01}` a blank line. Break English lines yourself with `{01}`.
- Line width: at most 2 x (longest Japanese line in that string, at least 8) letters - usually 16. The checker
  enforces it. Lines: the Japanese count, at most one more.
- Other codes (`{02}`, `{11}`, `{05}` ...) are control bytes: keep them, same order, same place (usually the end).
- ASCII only. Allowed symbols (they take 2 letters of width): ○ △ □ ＊ 鳩 (= a heart ♥) 上 (▲) 下 (▼) 感 (!!) 擬 (!?).
  The Japanese uses 鳩 for ♥: keep the hearts. Write "..." for …, plain quotes for 「」.
- Kana-only words in raw rows (kind `raw`, word lists: places, topics, names): short English words, Title case
  not needed; same width rule.
- Short strings are often menu choices or labels: keep them short and parallel with their siblings.
- Be concise: the box is small and English is long. Cut filler, never meaning.
- Run `python3 -X utf8 tools/check_script.py work/tr/out_NN.tsv` and fix everything it reports.

## You may write only
`work/tr/out_NN.tsv`. Don't edit text/script.tsv, tools, the glossary or other files; no commits.

## Report (final message, short)
Rows done / skipped, recurring terms you chose (`JP<TAB>EN`), anything you were unsure about (addr + why).
