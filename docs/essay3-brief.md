# Essay pass 3 - Segare Ijiri (PS1)

Same job as docs/essay2-brief.md (read it and docs/essay-brief.md first, then glossary.md): fix the lines below in
text/script.tsv (column 6 only). Screenshots: work/qa/tour3/recNN-pK/fNNNNNN.png (recNN = NN-th "Txx xx" menu in
script.tsv order, pK = option K on every reel). Japanese is column 5. Do all the work yourself; no subagents,
builds, emulators or commits. Do not touch text/exe.tsv, text/fmv.tsv or text/gfx/.

## Findings (run frame: shown text)
- rec03-p1 f002650 "Hakama Race" but the card after says "Hakama King"; rec03-p3 "Town hall Pats" vs card
  "Town Hall Uncle Tama".
- rec06-p2 "Issue 3 / Pretty"; rec07-p2 "On the ground / Roundly / crouch down"; rec07-p3 "Real / Escape / or whatever".
- rec09-p2 f003650 "It's Funba... Huh?" after the creature "Stomp Rumba" (Funba = raw romaji of フンバ): match the name.
- rec10-p2 "Soop Fest"; rec10-p3 "Plo Talk".
- rec11-p3 f002800 Dear Customers card quotes the essay as "Chin-Poko-Shut Up" while the pick read
  "Penis Won't shut up": make the quote match the reels.
- rec17-p2 "Pepper Garlic Supposed" (answer to "What's CG?").
- rec19-p1 f003600 trinket "Kobin" (小瓶 = a small bottle/vial): English name. It is a raw word-list name: it must
  fit its slot (codec errors otherwise), same as the other shortened raw names.
- rec19-p2 "Scared and Bean bun"; rec19-p3 "Beauty! the Beast".
- rec21-p2 "Breathing on it Gently pat"; rec21-p3 "With a hanky Lonely polish".
- rec23-p2 f003350 "Wanna meet the girl" (after "How's it read?").
- rec33-p2 f003200 caption "Steel leaks / when it / must!!" (e.g. "Even steel / lets it out / when it must!!").
- rec34-p3 f003200 "Well held in" (e.g. "You held it in!").
- rec36-p3 f003550 "Z, ever?" (ときどき、Ｚ？ = "Sometimes, Z?").
- rec44-p1/p2/p3 and rec45 f002300: the second reel shows no options at all (only a blank piece), result
  "Sonny, about it". Give that reel visible pieces that read in every pick order.
- rec44-p2 f003450 "Split" / "K. Robo?" captions before the creature "Robot".
- rec48-p1 f002450 "Exercise or / Let's do it" (also "Poop or Let's see", "Trivia or Let's tell").

## Space
The text area is full: the rows you touch must total no more characters than now. Then run
`.venv/bin/python tools/script_codec.py`: it must end with `ok (0 errors)`; on errors shorten what you changed.

## Report (final message, short)
Per finding: the new text, or why left. Codec result.
