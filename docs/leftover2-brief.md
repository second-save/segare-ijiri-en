# Leftover pictures, pass 2 - Segare Ijiri (PS1)

Same job and rules as docs/leftover-gfx-brief.md (read it, docs/graphics-brief.md and the tools/gfx.py /
tools/fmv.py docstrings). Screenshots now in work/qa/tour3/recNN-pK/fNNNNNN.png, logs work/qa/tour3/recNN-pK.log.
Edit only text/gfx/*.tsv and text/fmv.tsv; scratch under work/gfx/prev/leftover2/. No subagents, disc builds,
emulator or commits. Preview every change (`fmv.py preview` / gfx previews) and look at the result.

## Findings (run frame: what)
- rec10-p1 f003150: "うんどう会" flies in during the tunnel video before the "SPORTS DAY" overlay; f003200 still has a
  smudged remnant under SPORTS DAY.
- rec30-p3 f002800/f002900: Butt Dew box: small vertical Japanese down the left edge of the orange label and the
  "銘菓" seal top right.
- rec48-p3 f002650: red stray mark inside "Arrow" (between r and o) in "Sonny, why are you an Arrow?".
- rec48-p2 f004100-004200: blurred erase smudges around "ACHOO!" and behind "Is it Sonny...?"; "ACHOO!" covers the
  sneezing figure (move/shrink it if the panel allows).
- rec04-p3 f002900: dark smudge behind/right of "I give up." caption.
- rec03-p1 f002900: 王 on the Hakama King's red robe; rec03-p2 f002900: 王子 on the White Horse Princeman's chest.
- rec29-p1 f003200: "Squashed" runs under the bottom-right ○Next prompt; rec44-p3 f002900: "Under-floor storage
  too!" likewise. Keep captions clear of the prompt area (bottom right, about x>=230,y>=200 at 320x240).
- rec02-p3 f002800: caption "Looking for an opponent / is easier said than done..." touches the left screen edge;
  rec08-p2 f002900/f003050: "Noon" / "Evening" touch the right edge. Keep >= 8 px margins.
- Wedding card (T01/T0109.STR): it was re-rendered after your last fixes; check the preview of its final frames:
  no stray dot after "Be nice", no grey smudges above "55 Turd Lane" or "The two of us".

## Report (final message)
Per finding: source, rows changed, previewed ok / could not (why).
