# Leftover pictures, pass 3 - Segare Ijiri (PS1)

Same rules as docs/leftover2-brief.md (read it and what it points to). Screenshots: work/qa/tour4/recNN-pK/.
Edit only text/gfx/*.tsv, text/fmv.tsv and, if a finding needs a new generator option, tools/gfx.py / tools/fmv.py
(keep existing rows rendering the same: after a tool change run `gfx.py check` on every directory and compare a few
previews before/after). Scratch: work/gfx/prev/leftover3/. No subagents, disc builds, emulator or commits.
These are the last picture issues before release: fix each fully, or explain exactly why not.

## Findings
1. Butt Dew box, open lid (T28 T2803.BIN/001, rec30-p3 f001850): fine print along the lower-left of the label and
   the dark seal box top right (closed lid /000 now shows "YUM"). Erasing by colour eats the same-colour label
   border: use a mode that rebuilds from surrounding texture / a clean patch (e.g. copy from the closed-lid
   image's cleaned label if they share art, or a rect fill with the label colour that stops at the border).
   Also remove the faint dark specks left of "Butt" on /000.
2. Wedding card wipe (T01/T0109.STR frames 91-99, rec02-p3 f004250): the original Japanese card shows during the
   zigzag wipe (card split in two halves shifted apart, motion-blurred). Make those frames show English: e.g.
   build each from the English frame 100 card, cut and shifted like the original halves, or blur the text areas
   so no Japanese is readable. Must not look worse than a brief blur.
3. SPORTS DAY (T10/T1001.STR ~frames 87-103, rec10-p1 ~f002150): faint blurred band behind the white title, and
   faint white blobs around it from erasing the 3D title.
4. ACHOO (rec48-p2 f002600 / f002900, the yellow "ACHOO!!" panels): grey smudge above "HOO" and left of the "A".
   Find the image (OPED or T01 tsv rows) and clean it.
5. rec44-p3 f002150: "3F Dance Hall" ends ~2 px from the ○Next prompt: keep >= 8 px; and "The attic is for
   keeping an eye on the world" covers the pointing hand and roof: reflow/shrink to keep clear of the drawing.

## Report (final message)
Per finding: what changed, previewed ok / could not (why). Any tool change and its check.
