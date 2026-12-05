# Graphics brief - Segare Ijiri (PS1)

You translate the Japanese text baked into this game's still images (story panels, cards, signs) into English.
The images are redrawn by a generator from rows you write; you never edit pixels yourself.
Work only on the directories named in your dispatch. Do all the work yourself; do not dispatch subagents.

## The game
Segare Ijiri ("Sonny-poking", Enix 1999) is an absurdist toy: a giraffe Mom (ママ) and her son Sonny (せがれ, a
little boy with a big yellow arrow for a head) wander a surreal world of naked squatting men, poop, penguins and
rhymes. The text is kids'-book simple, deadpan and silly. Mom ends lines with ヨ/ネ: casual, a bit smug.
Keep that voice: short, punchy, natural spoken English, jokes and wordplay kept (rewrite a pun so it works in
English rather than translating it literally). Onomatopoeia: an English equivalent (ドキドキ thump-thump, ブルブル
brrr) unless it is a name. No honorifics. No abbreviations to save space.

## Read first
1. `glossary.md` - use these names exactly (せがれ = Sonny, ママ = Mom).
2. `tools/gfx.py` docstring - the row format and options. The shared terms other directories already use are
   in the glossary section "Graphics terms" (Ride, Flyer, Diver, Digger, Gadget, Floater, Kudan, Dream Door...).
3. The pilot: rows for `HS1A.BIN/*` in `text/gfx/MYHOME.tsv`. Copy their approach.

## Your files
- One spec per directory: `text/gfx/<DIR>.tsv` (append; keep any rows already there unless they are wrong).
- Scratch previews only under `work/gfx/prev/<DIR>/`.
- Do not edit anything else: not `tools/`, the build, `glossary.md`, other directories' specs. No commits, no
  emulator, no builds. If the generator can't do something, say so in your report.

## For every image of your directories (`.venv/bin/python tools/gfx.py todo DIR` lists what's left)
1. Read `work/gfx/<DIR>/<PACK>_<NNN>.png`: the image at 2x with a grid every 20 image pixels (magenta every 100,
   labels in image pixels). Coordinates you write are image pixels (the 320x240 image), not 2x pixels.
2. Images in a pack are consecutive panels of one scene: read the pack's images in order before translating them, so
   who is speaking and what the joke is stay clear.
3. No Japanese text in it (or only tiny unreadable art detail): write `PACK.BIN/NNN<TAB>none`.
4. Otherwise one row per text block (a block = lines in one colour that belong together):
   `PACK.BIN/NNN<TAB>x,y,w,h<TAB>colour<TAB>日本語{n}二行目<TAB>English{n}line two<TAB>opts`
   - box: generous, a few px round the whole block, but not over other text of the same colour.
   - colour: the fill colour of the letters (white, black, red, yellow, blue, green, pink, orange, purple, brown,
     gray, or RRGGBB). Outlined text: give the fill, the outline is detected.
   - Break English lines yourself with {n}. Same number of lines as the Japanese or one more is usual.
   - Vertical Japanese, or a block too small for English: draw it elsewhere with `to=x,y,w,h` (an empty area of a
     plain or blurry background near it). Vertical text: the English goes horizontal.
   - Furigana (tiny reading above kanji): its own row with English `-` (erase only).
   - Row order doesn't matter: every row's text is found on the original image and erased first, then all the
     English is drawn, so overlapping boxes never wipe each other's English.
   - Vertical, outlined or shadowed text often leaves a faint ghost: give `pad=5` or `pad=6`.
   - The colour is a hint: the commonest colour near it in the box is taken as the text. If the background is
     close to the text colour (big areas vanish in the preview), give a hint far from the background.
   - Several colours in one line: one row per colour. A `to=` box for vertical text that's narrow makes tiny
     text: break the English one word per line or pick a wider empty area.
   - Several speakers in one image: one row per balloon/block.
   - Sound effects drawn as big art letters: translate them too when they're plain coloured letters; when they're
     painted art (gradient, 3D), translate only if the generator handles it well, else leave and list in report.
   - Text already in English/romaji: leave it (no row needed beyond `none` if that's all there is).
5. Check: `.venv/bin/python tools/gfx.py preview DIR PACK.BIN/NNN ... --out work/gfx/prev/DIR/x.png` (4-6 images per
   call), Read the png (left original, right English) and fix: leftover Japanese pixels (widen the box or raise
   `pad=`), text over faces or important art (use `to=`), unreadable or tiny text (shorter English or `to=`), wrong
   colour. A red title line in the preview means a warning; fix it or explain it in the report.
6. At the end `.venv/bin/python tools/gfx.py check DIR` must print `ok`, or every remaining line must be in your report.

## Report (your final message, short)
Per directory: images with text / none / not done (and why), new terms (`JP<TAB>EN`) you used for recurring names,
generator limits you hit. Nothing else.
