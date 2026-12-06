# Essay pass 2 - Segare Ijiri (PS1)

Each stage has an essay menu: reels of word pieces (rows right after the stage's "Txx xx" row in
text/script.tsv); the picks are joined into a result line, then the stage plays a scene whose captions depend on
the picks. An in-game tour played every stage taking the 1st, 2nd or 3rd option on every reel
(work/qa/tour2/recNN-pK/fNNNNNN.png = 320x240 screenshots; recNN = the NN-th "Txx xx" menu in script.tsv order,
pK = option K on every reel). Reviewers flagged these as nonsense or broken English. Fix them in
text/script.tsv (column 6 only). Read docs/essay-brief.md first (control codes, {05} joins, even lengths, puns on
the same picks) and glossary.md. Open the screenshots to see the context; the Japanese is column 5.
Do all the work yourself; no subagents, builds, emulators or commits.

## Findings (run frame: shown text)
- rec02-p1 f001500 "Cheery a reply do"; rec02-p2 "Rushing running end up"; rec02-p3 "Inverted a partner look for"
  (rec02's reels must read as English in every pick order: rework the whole record).
- rec03-p1 "Hakama Kingce"; rec03-p2 "White horse PrinKong" (the T03 prince pun only works at one pick; the other
  picks must still read as words).
- rec06-p2 "Fourth Pretty".
- rec08-p3 f001750 captions "Sneakily," / "at the air" / "I chop.".
- rec13-p3 f003050 caption "Pit toilet"; rec13-p3: reels say "Unbaba" but the video says "Ubaba" (pick one).
- rec15-p2 f002300 "Eh / Let's eat with the girl".
- rec17-p3 f002100 "Eh" / "Black, skip the rest".
- rec19-p1 f002300 "Kobin!" after "Stop staring!"; rec19-p2 f002150 "A dark scary.".
- rec22-p1 f002000 "Gu-gu-gu allowed?"; rec22-p2 "Whole noodles roast" (too wide: clipped at the left edge)
  and "Great" / "Here to cover this.".
- rec23-p2 f002200 "How to read it?" / "Want to see my girl".
- rec24-p2 f002400 "Xie" / "Nino.".
- rec25-p1 f002300 "Eat Sonny, yum" after "I'll get her sweet potato fudge!".
- rec27-p2 f002100 "Ogre ogre..." after "Glub...".
- rec29-p1 f002450 "Ant is ant"; rec29-p2 "1 Kilos Hurdles"; rec29-p1 f001100 "100"/"10K" drawn as a big "10" and a
  squashed "0" (full-width digit mixed with ASCII: make each such piece all ASCII or all full-width).
- rec31-p1 f001950 "Po" then "I'm a boy".
- rec32-p1 f002300 "How often / it cried?"; rec32-p2 f002150 "Brrr" / "Battle stuff. / ...What's that?".
- rec42-p2 f002150 "Captain! Where to!?" answered by "Raise me".
- Every run: "Son !!", "Mom 's", "Sonny 's": a gap before a Shift-JIS "!!" or before "'s" (odd-length piece
  padded with a space). Make the piece before it even-length, or put the "'s"/"!!" in the same piece.

## Space
The text area is full. The rows you touch must total no more characters than now. Then run
`.venv/bin/python tools/script_codec.py`: it must end with `ok (0 errors)`; on "out of text space" shorten
something you changed.

## Report (final message, short)
Per finding: the new text, or why left. Codec result.
