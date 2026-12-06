# Leftover Japanese pictures - Segare Ijiri (PS1)

The in-game tour (work/qa/tour2/recNN-pK/fNNNNNN.png, 320x240 screenshots of the English build) still shows
Japanese in these pictures. For each: find the source, add or fix its rows, preview, and report.
Follow docs/graphics-brief.md (voice, rules, files) and tools/gfx.py / tools/fmv.py docstrings.
Do all the work yourself; no subagents, no disc builds, no emulator, no commits. Edit only text/gfx/*.tsv and
text/fmv.tsv (append or fix rows); scratch under work/gfx/prev/leftover/.

## Findings (run frame: what)
- rec01-p3 f002000 / rec03-p3 f003500 / rec26-p3 f003350 / rec35-p3 f003350: the wedding card
  (わたしたち けっこんしました / これからもヨロシク / an address / うんこ すすむ ももよ(旧姓うんち)) shows in Japanese during the
  zigzag/lightning wipe into the English card; the English card f002050 also has faint Japanese smudges above
  "55 Turd Lane" and reads "Be nice . to us!" / "Be nice , to us!" (stray space). Likely a second copy of the
  image (another pack entry or a video) used by the wipe.
- rec26-p1 / rec35-p1 / rec45-p1 f001850: "Too bad! MISS!!" and "You did it! WIN!!" screens: tiled katakana
  background マクエマク... (decide: redraw as an English pattern only if the generator can; else report).
- rec05-p1 f001950-f002300: vertical hand-written kana beside the face drawing (behind "Sunday painter").
- rec05-p2 f002250: cat drawing "できましぇん。" and "ニャー".
- rec05-p3 f002000-f002300: "やみあがりは きついっスよ。".
- rec04-p3 f001750: "Now open!" photo with the sign 冷し中華.
- rec44-p2 f001800-f002450: hand-drawn "ともだち" / "ともだち?".
- rec39-p2 f001750: tiger drawing "ガオー!".
- rec30-p3 f001850: "しりつゆ" label on the open souvenir box (and small Japanese around the "Butt Dew" sticker).
- rec15-p1 f001000: the sack on the "Please lift me up." card has 荷.
- rec07-p3 f001850/f002000: faint smudge above "Ugh, I give up!" (an erase that left marks).
- rec25-p1 f000950: pink katakana "コト" above the house icon, bottom-left HUD (in every run).
- rec34-p3 f002400 / rec44-p1 f002850: the item icon in the born circle carries 友; rec13-p2 / rec18-p3: 危.

To find a source: the stage is in the run's log (work/qa/tour2/recNN-pK.log, "map Txx"); look in
work/unpacked/<DIR>/ (TIMs; `text/gfx/<DIR>.tsv` rows, "none" rows may be wrong) and in text/fmv.tsv /
`fmv.py frames` for that stage's videos (T??/T????.STR, MYHOME*/...). Compare with the screenshot.
3D textures on models count as pictures too when they are a TIM you can find.

## Report (final message)
Per finding: source found (pack/entry or video+frames), rows added, previewed ok / could not (why).
