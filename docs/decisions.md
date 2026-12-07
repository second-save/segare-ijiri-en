# Decisions (user rulings, 2026-12-05)

- **Scope v1: all on-screen text.** Font text (EXE, word list), mini-game overlays, menus/banners drawn as
  graphics. Voice (XA, unsubtitled in the original) is a later phase. Options offered: text+subtitles now,
  font text only.
- **せがれ = "Sonny".** Mom calls him Sonny. Options offered: "Segare" as a name, "the Kid".
- **Credits: English, Western name order** ("Yasuhiro Fukushima"). Options: Japanese order, keep Japanese.
- **Pre-approved:** keep going through the phases, report at the end with a playable build.
- Engine (mine, not a ruling): English is ASCII; each 2-byte text cell draws two 8x16 letters (glyph hook),
  so a string's byte length is its pixel width / 8, the same budget as the Japanese.
- **Penguin karaoke lyrics: English translation** (2026-12-07). Options: romaji (matches the sung audio), keep
  Japanese. Each English line has the Japanese byte length exactly: the wipe is timed per 16-px cell from the
  original timing table and the line is centred by strlen, so equal length keeps the wipe on the line's edges.
