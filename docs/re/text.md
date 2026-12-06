# Text and data recon (Segare Ijiri, SLPM-862.30)

## Disc
- Track 1 MODE2/2352, ISO9660 with dirs OPED, MYHOME, MYHOME2, ETC, T01..T40, BDGAME (tools/disc.py).
- `*.STR` FMV (239), `*.XA` voice/music (45, Mode 2 Form 2), `*.VB` sound banks, two CD-DA files on tracks 2/3.
- `*.BIN`, `*.AN2`, `*.TAZ`: packs = u32 offset table (first offset = table size) + LZW entries; BIN entries are
  TIMs (scene art, ~2000). `TODxxF.AZ` = one LZW blob, 80x80 stage map. BDGAME/*.BDM = mini-game code overlays
  (loaded at 0x801C26xx), uncompressed, with their own Shift-JIS text and font tables.
- LZW (EXE 0x800316BC): u32 size, MSB-first codes from 9 bits; code<0x100 literal; entry = (output pos, len);
  table resets at 0xF00 entries. tools/lzw.py reproduces the original compressed bytes exactly.

## EXE (load 0x80010000, file offset 0x800, gp = 0x8014FF44)
- Main font: charset table 0x80012924 (Shift-JIS codes, lookup 0x8002BF2C stops at 256), glyphs 16x16 4bpp in
  SGRTIMAZ.BIN entry 1 (16-bit TIM 64x256 at VRAM 704,0), 16 glyphs per row. Renderers 0x8002BF8C (called by
  0x8002C0C0) and 0x8002C548 fetch each glyph with StoreImage (0x8001C364) and write 4bpp into a buffer that is
  uploaded as a texture; width = strlen/2 cells.
- Custom glyphs on kanji codes: 鳩 ♥, 感 !!, 擬 !?, 上 ▲, 下 ▼, 空 blank, 米 ※, 出/戸/等/部/解/壱/死/様/菜/宇/堕/戻/終/有/嫌/歩/運/図/後/回 = small kana
  ligatures (でちゅ, とか, など, デス, ザマス, なの, ...).
- Strings: 0x80012800-0x80016700 (.text consts, 4-aligned) and .sdata 0x801502C0-0x80150800; most are
  referenced by pointer tables (e.g. title menu 0x80116F0C: はじめ, とちゅう, たらい, せってい + suffix からいじる
  via 0x80150310). Byte 0x01 = line break inside a message.
- Thin font ("hash font", 0x8002BC4C via 0x8002C160): font object 0x800DC0AC, 16-bucket hash on the code,
  mask-coded 32x32 glyphs. Used by the help bars; ASCII pairs hooked (build.py hash_hook/plane_hook -> ascii32).
- News ticker (quake / acquaintance bulletins, 0x800376A0 / 0x80037970, strings 0x800148B4-0x80014B30 + .sdata
  names 0x801501DC-0x80150228): sprintf into 0x801B6E68, then 0x800357AC draws it into a 256x32 4bpp buffer
  (2 lines, 0x0A = line 2) with BIOS Krom2RawAdd kanji. build.py TICKER_ASM rewrites that function to draw
  every unit through glyph(): 32 ASCII chars per line. Test: tools/lua/ticker_test.lua + tools/ticker_view.py.
- Settings screen = scene script entry 4 (title option 3 -> 0x80027844(4)); its labels are script strings
  0x800C7330.. read in sequence by 0x80026128 (NUL padding skipped).
- Dead space used for code: MIDI debug strings 0x80013FC4-0x800143CC (their only printf, 0x8002EA20, is nopped).
- Packed word list 0x800C818E-0x800C8714: ~140 names (doors/places/topics), each NUL-padded to even length, inside
  a scene-script area (bytecode with "T39 39", "OPED 00"). No pointer or lui/addiu reference: reader unknown.

## VRAM / emulator
- PCSX-Redux here has no GPU.getVRAM: save a state and run tools/state_vram.py (VRAM = last 1 MB field 3).
- Title screen: "▲ <option> & poke! ○" carousel; options New game / Continue / Tub time / Settings.
