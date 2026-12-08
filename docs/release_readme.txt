Segare Ijiri (PlayStation) - English translation v{version}
==========================================================

An unofficial fan translation of Enix's 1999 PlayStation game Segare Ijiri (せがれいじり, SLPM-86230).
The patch holds no game data: you need your own copy of the Japanese disc.

How to patch
------------
1. Your disc must be the Redump BIN/CUE dump: three files plus a .cue.
     Segare Ijiri (Japan) (Track 1).bin
     Segare Ijiri (Japan) (Track 2).bin
     Segare Ijiri (Japan) (Track 3).bin
     Segare Ijiri (Japan).cue
   Check Track 1 against the hashes at the end of this file. A single-.bin dump won't work.
2. Apply "Segare Ijiri (English) (Track 1).xdelta" to Track 1 with any xdelta3 patcher
   (Delta Patcher, xdelta UI, or: xdelta3 -d -B 1073741824 -s ORIGINAL PATCH OUTPUT).
3. Put the patched file in place of Track 1, under the original file name.
   Keep Track 2, Track 3 and your .cue as they are.
4. Load the .cue in your emulator (or turn the .cue into a CHD, e.g. chdman createcd).

The patched Track 1 is about 1 MB bigger than the original; that's expected.

Start the game from a cold boot. Savestates made before patching hold the old code and won't show the
translation.

Tested in DuckStation and PCSX-Redux.

What's translated
-----------------
- All on-screen text: Mom's lines, the essay reels and their answers, menus, the news ticker, the memory card
  screens, settings, mini-games, the Penguin karaoke lyrics and the staff credits.
- Text drawn as pictures: menus, banners, signs, title cards and the mini-game cards, redrawn in English.
- Text inside the movies: redrawn in English in the 72 videos that have any.

Left in Japanese
----------------
- The voices: they have no subtitles in the original either.
- The せがれいじり logo.
- Lettering that is part of 3D models, paintings or rotated art (a few wall and roof signs, some wallpaper
  names in the movies), and a few small textures on trinkets in the house.

Known issues
------------
- Some movie frames with English text look a little blockier than the rest: those frames were already at
  their size limit.

Credits
-------
Translation, hacking and testing: Antoine Clerc-Renaud (second-save).
Made with the help of AI (Anthropic's Claude) for reverse engineering, tools, translation drafts and review.
Fonts: Spleen by Frederic Cambus (BSD 2-Clause), M+ Rounded 1c by the M+ FONTS Project (SIL OFL 1.1).

Segare Ijiri belongs to Enix (now Square Enix) and its other rights holders. This is an unofficial,
non-commercial fan work, not affiliated with or endorsed by them. Don't share pre-patched images.

Support: https://ko-fi.com/second_save
Source: https://github.com/second-save/segare-ijiri-en

Hashes
------
{hashes}
