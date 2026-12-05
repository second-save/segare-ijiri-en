# Status (2026-12-05)

## Done
- Recon: disc layout (`tools/disc.py`), LZW codec byte-exact with the original (`tools/lzw.py`), packs = TIMs
  (`tools/pack.py`, `tools/unpack_all.py` -> work/unpacked). Notes in docs/re/text.md.
- Engine: ASCII-pair glyph hook (`tools/build.py` GLYPH_ASM in the dead MIDI-debug-string cave 0x80013FC4,
  both main-font renderers patched). 8x16 Spleen bold in font texture bands 0-2 (`tools/asciifont.py`).
- EXE strings: `text/exe.tsv` (extract_exe.py + merge_en.py). ~270 translated: UI, memory card, mood
  messages, Mom's help lines, credits. Overflowing strings are moved to the cave pool (refs rewritten).
- Boot check: title menu and memory card box show English (work/qa/e1).

## Next
1. Word list (packed, 0x800C818E): find the reader, repack translated words (words.py).
2. News ticker strings (hash font, 0x8002BC4C renderer, font object 0x800DC0AC): need an ASCII path.
3. Mini-game overlays BDGAME/*.BDM: own text + font tables.
4. Graphics text survey (~2000 TIMs, FMV): load menu "ロードしちゃう/やっぱりやめる", title, etc.
5. Debug tool to reach scenes (phase 2), then QA routes.
6. Unverified pairing of Mom's two-line help messages, "とちゅう"+"からいじる" title concat: check in game.

## Open questions
- Save template 0x80015300 (digits written in place) and 0x80015388 kept byte layout; verify on a save.
