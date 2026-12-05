# FMV redraw brief - Segare Ijiri (PS1)

You write the spec rows that redraw the Japanese text in the game's videos in English. A generator erases the
Japanese on every frame and draws your English; you never edit pixels.
Work only on the videos named in your dispatch. Do all the work yourself; do not dispatch subagents.
No builds, no emulator, no commits, no edits outside your own files.

## Read first
1. `glossary.md` (Sonny, Mom, the "Graphics terms" section) and `docs/graphics-brief.md` §The game (voice, tone).
2. `tools/fmv.py` docstring (row format, `ref=`, `move`, `hold`) and `tools/gfx.py` docstring (colour, opts:
   `to=`, `pad=`, `outline=`, `size=`, `align=`...).
3. The survey rows for your videos in `work/fmv/survey/*.tsv` (frame ranges, Japanese, a draft English) and the
   pilot row in `text/fmv.tsv`.

## Your file
`work/fmv/spec/<your name from the dispatch>.tsv`, rows in the `text/fmv.tsv` format:
`VIDEO<TAB>first-last<TAB>x,y,w,h<TAB>colour<TAB>日本語{n}二行目<TAB>English{n}line two<TAB>opts`
A surveyed video that has no real text after all: `VIDEO<TAB>none`.

## For every text block
1. `.venv/bin/python tools/fmv.py frames VIDEO` once (decodes the frames to `work/fmv/png/`), then
   `.venv/bin/python tools/fmv.py grid VIDEO N work/fmv/prev/<name>/g.png` on a frame where the text is fully
   shown, to read the box (image pixels, 320x240). Check the first and last frame the text is visible (survey
   ranges may be off by a few frames): a frame left out shows Japanese for 1/15 s.
2. Pick the mode:
   - text still, background moving or still: default; give `ref=N` (a frame where it is fully visible).
     Fade-in/out is handled from the ref frame: include the faint frames in the range.
   - text moving or zooming: `move`, box covering its whole path. Per-frame detection needs the text fully
     opaque; if it also fades, split the range: faint frames as a separate row with `ref=`.
   - the whole picture holds still (title card): `hold ref=N`.
   - several colours in one block: one row per colour, the same English only on one of them, `-` (erase only)
     on the others; or a `to=` box.
   - big painted/3D letters the generator can't erase cleanly: try; if the preview is bad, leave them out and
     list them in the report.
3. English: short, natural, in the game's voice, puns rewritten to work in English. Same line count as the
   Japanese or one more. Captions must read in the time they're on screen.
4. Preview: `.venv/bin/python tools/fmv.py preview VIDEO [N ..] --out work/fmv/prev/<name>/x.png` (with no N:
   first/ref/last of each row; add a faint frame or two). Read it (left original, right English); fix leftover
   Japanese (widen box, `pad=`), wrong colour (`outline=RRGGBB` for outlined captions: detection often misses
   soft outlines), unreadable text. A red title line is a warning: fix it or explain it.
   The preview reads rows from `text/fmv.tsv` only: to preview, run with env `FMV_SPEC=<your file>`.

## Report (final message, short)
Videos done / none / left (why), terms you used for recurring names, generator limits you hit.
