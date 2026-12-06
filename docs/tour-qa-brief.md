# Tour visual-QA brief - Segare Ijiri (PS1, English patch)

Read-only review. Do not edit, build, run emulators, commit, or dispatch subagents.
Input: contact sheets `work/qa/tour3/recNN-pK/sheet*.png` (each tile labelled with its frame; the PNG frames
`work/qa/tour3/recNN-pK/fNNNNNN.png` are 320x240, open one only to read small text). Each recNN-pK is one stage
played taking the K-th option of every essay reel (the menu shows the reels; the result card joins the picks).
Frames before ~950 are the house and repeat in every run: skip them. Japanese "けんか" etc. in pK runs that
also appear in p1 only need reporting once. `glossary.md` has the names (Mom, Sonny, ...).

For each record report, as short lines:
- `recNN-pK fNNNNNN <kind>: <what you see>` for every problem: Japanese text still showing (say where: dialogue box,
  sign, picture, HUD), text cut off / overflowing its box / overlapping, garbled letters or wrong glyphs, broken
  English, a crash or black/frozen screen (same picture to the end while presses continue).
- `recNN-pK ok` when nothing is wrong. Also flag an essay result that reads as nonsense English.
Known and accepted (do not report): hand-drawn kana in the T05 drawings and T39 ともだち (line-art
animations), the katakana pattern behind MISS/WIN, the pink コト on the house HUD icon, kanji on item icons (友,
危...), the Japanese wedding card during its ~0.4 s wipe, the hand-drawn doodles on essay cards (みたヨ, おはよう,
荷, つる), letters scrambling during reel/result animations.
Ignore: emulator video glitches in full-motion video (blocky/stalled FMV), Japanese in the `せがれいじり` logo,
3D models with painted lettering. Quote the English exactly when it reads wrong. Final message = the list only.
