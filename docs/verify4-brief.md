# Verify tour-3 fixes on tour 4 - Segare Ijiri (PS1)

Read-only QA. Screenshots of the new build: work/qa/tour4/recNN-pK/fNNNNNN.png (every 50 frames, 320x240; ignore
frames before 950). Build your own labelled, deduplicated sheets in your scratch dir with
`python3 ~/.claude/skills/translate-retro-game/scripts/sheet.py DIR --from 950 --changed 0.02` (and --crop/--zoom on
single frames). Japanese text in text/script.tsv col 5 if you need context. No edits, builds, emulators, git.

For each item: FIXED, NOT FIXED (what you see), or NEW PROBLEM (Japanese, overflow, garbled/cut text, stray
marks, nonsense English) with run + frame. Also report any new problem you notice in the runs you open.

## Items (old problem -> expected now)
- All runs: capital G looked like 6 ("6lub", "C.6.") -> a clear G (rec27-p2 ~f003150, rec25-p2 ~f003350/f003650).
- Creature card "X / born in Outside" -> "X / came from <place>" (rec01-p1, rec17-p3, rec20-p1).
- Wedding card (rec01-p3, rec26-p3, rec35-p3, rec45-p3, rec47-p3 ~f003100-f004500): no dot after "Be nice", no grey
  smudges above "55 Turd Lane" or "The two of us" or the title.
- rec02-p3 ~f002800 opponent caption not touching left edge; rec08-p2 ~f002900/f003050 "Noon"/"Evening" off the right edge.
- rec03 p1/p2/p3: results "Hakama King!", "White Horse Princeman", "Town Hall Uncle Tama"; ~f002900 robe 王 -> "K",
  chest 王子 -> "P".
- rec04-p3 ~f002900 "I give up." without dark smudge.
- rec06-p2 "Issue 3's / pretty"; rec07-p2/p3 "On the ground / Curl up / and duck", "Reality / Escape / or whatever".
- rec09-p2 "It's Stomp... Huh?"; rec10-p1 ~f003150 no うんどう会, "SPORTS DAY" clean; rec10-p2/p3 "Hoop Fest", "Loo Talk".
- rec11-p3 result "Chin-Poko / Shut up" matching the Dear Customers card.
- rec17-p2 "Chili Garlic I bet"; rec19 trinket "Vial" (not Kobin); rec19-p2/p3 "Fear of / Bean bun", "Beauty & / the Beast".
- rec21-p2/p3 "Breathe on it / Gently pat", "With a hanky / Glumly polish"; rec23-p2 "It's 'Eye'!".
- rec29-p1 ~f003200 "Squashed" clear of the ○Next prompt; rec30-p3 ~f002800 Butt Dew box fine print gone, "YUM" seal
  (open lid f002900 may still show some: report what you see).
- rec33-p2 "Even steel / has to / let go!!"; rec34-p3 "Held it in!"; rec36-p3 "Z, at times?".
- rec44/rec45 all picks: second reel shows "secret" (not blank); results like "Sonny's secret / parts";
  rec44-p2 captions "Dumped" / "Robot?"; rec44-p3 ~f002900 "Under-floor storage too!" clear of ○Next.
- rec48-p1 "Exercise? / Let's do it"; rec48-p2 ~f004100 ACHOO panel clean; rec48-p3 ~f002650 no red mark in "Arrow".

## Report (final message, short)
One line per item, then new problems.
