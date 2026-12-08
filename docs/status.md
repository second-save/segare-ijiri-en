# Status (2026-12-07, build 1fe21934a77a)

## Done
- Released v1.0 2026-12-08: https://github.com/second-save/segare-ijiri-en/releases/tag/v1.0 (build 1fe21934a77a,
  patch = xdelta of Track 1, `tools/make_patch.py`; zip README from docs/release_readme.txt).
- Recon: disc layout (`tools/disc.py`), LZW codec byte-exact with the original (`tools/lzw.py`), packs = TIMs
  (`tools/pack.py`, `tools/unpack_all.py` -> work/unpacked). Notes in docs/re/text.md.
- Engine: ASCII-pair glyph hook in the dead MIDI-debug-string cave 0x80013FC4, both main-font renderers and both
  thin-font renderers (help bars) patched. 8x16 Spleen bold in font texture bands 0-2 (`tools/asciifont.py`).
- EXE strings: `text/exe.tsv` (extract_exe.py + merge_en.py), ~300 translated: UI, memory card, mood messages,
  Mom's help lines, credits, title menu, settings help bar. Overflow strings move into slot slack or the cave.
- Mini-games: `text/bdm.tsv` (extract_bdm.py), UI strings translated; BAL/INBE take full-width letters.
- Graphics: `tools/gfx.py` redraws text baked into TIMs from `text/gfx/<DIR>.tsv` (erase by text colour +
  diffusion inpaint, M+ Rounded 1c, palette kept). Build rebuilds packs (cache work/cache/gfx) and moves a pack
  that outgrows its sectors to the end of track 1 (CD-DA records shifted). Pilot: MYHOME HS1A.
  Graphics agents (docs/graphics-brief.md) translating per directory; `gfx.py todo DIR` / `check DIR`.

- Scene script (2538 strings, text/script.tsv): all English, by agents (docs/script-brief.md), then a
  shortening pass (docs/shorten-brief.md) and auto-restore of fuller wording where it fits.
  `tools/script_codec.py`: new decoder at 0x80025FD4 (same size): BPE dictionary (244 codes, index at the old
  table 0x80083790, entries in text holes or EXE slot gaps <0x80020000), 01 xx escape, FF/FE jumps (BASE/LOW
  relative) for overflow tails and duplicate strings. Blocks keep start+size; list members shift. The text region
  ends at 0x800CE678 (anim tables follow: rewriting them crashed with "AnimObj index range error").
  Checks: `script_codec.py` self-test, `tools/check_decoder.py` (runs the patched MIPS decoder on every block).
  `build.py --no-gfx` = 6 s build for text tests. Boot to house verified (no crash); script text not yet seen
  in-game (needs a debug route).

## Next
1. Graphics: every directory has a spec (1958 images). Full build ok (446 packs, track 1 +470 sectors), boots to
   the house; load menu English. Left Japanese on purpose: 3D/painted/rotated lettering (agent reports), T2115
   (erase eats outlines), rainbow-letter T20 images. Generator follow-up: a no-grow erase option (strokes touching
   same-colour art), separate English colour, then revisit those. 305 "shrunk" warnings, mostly pinned/accepted.
   Next: in-game visual QA (needs the debug tool: blind routes drift, runs are not deterministic).
2. FMV (user allowed jPSXdec 2026-12-06): 239 videos surveyed (work/fmv/survey), 86 with Japanese; text/fmv.tsv
   (1048 rows, 72 videos) redrawn by tools/fmv.py (render 17 min -> work/fmv/out; build patches with jPSXdec
   partial-replace, then zeroes the old bytes jPSXdec leaves after each new frame). `fmv.py verify` decodes back:
   147 frames lose quality (frames already full: item cards, OPEN1). Left Japanese: T26 wallpaper names (4 videos),
   T1624 neon, T0420/T0421 price tag, T0704/T0705 carved カベ, T3304 ろぼ, 3D roof/wall lettering in HS9E, T0210/T0219
   3D ハイ!, T0403 カメン, the せがれいじり logo, and short blurred/transition frames (agent reports).
   PCSX-Redux shows MDEC glitches/stalls in the intro on the ORIGINAL disc too. DuckStation (headless regtest,
   tools/ds_run.py, 2026-12-07): the opening video plays clean on the English build (work/qa/ds3, new-game route
   to "Press x to jump"). All 72 patched videos checked there (tools/ds_fmv.py --all, work/qa/fmvw.log): a scratch
   disc swaps the OPEN1 record of the EXE video table (0x800E155C, 12-byte records) for the target video, so the
   new-game route plays it at ~frame 1680; every replaced frame is found among the shots, mean error <= 14.8 (worst
   10 eyeballed: right frame, only MDEC blockiness around text, e.g. T2303 STICK, T3803, T1503 SAAAFE).
3. AN2 animations (57, `tools/an2.py sheet`): frame 0 = play order, frames = 1-bit RLE (00-BF skip b+1, C0-FF
   ink b-BF), 320x240. Line-art character animations, no text seen. The essay-card doodles (みたヨ stamp, おはよう
   T02, 何 T15, つる T21) are NOT AN2 nor any TIM: drawn straight into the framebuffer, likely vector strokes.
   Solved later: LZW 4bpp bit-plane frames, redrawn by tools/doodle.py (item 6).
4. Word list (packed, 0x800C818E): reader unknown.
5. News ticker: done (renderer rewritten to use glyph(), strings + place names translated; checked by
   tools/lua/ticker_test.lua, not yet seen in its real scene). Settings screen: done (script text, verified in-game
   through all pages; route in docs/re/text.md). SGRTIMAZ.BIN has no Japanese UI labels left to redraw.
   Fixed 2026-12-06: the scene-text decoder read registers in R3000 load delay slots (wrong dictionary entries; hung on the settings
   screen). mips.assemble now rejects load-delay hazards.
6. Debug tool: tools/debug/warp.sh REC (warp.lua moves the script pointer, gp+0x65c, at the first menu opcode
   0x0301 [rec, k, k reel sizes] to stage REC's own opcode, so its real menu and script run). PICK=n takes the
   n-th option of every reel. tools/debug/tour.sh OUT "1 2 3" = all 48 stages x picks, 3 emulators at a time.
   (Before 2026-12-06 evening the warp swapped only the record and kept rec 1's 2-reel layout: 3rd reels missing.)
   Tour of all 48 records (work/qa/tour) reviewed 2026-12-06: list garbling fixed (overflow tails return to the
   string's NUL), 48 mis-classified lines translated, essay reels reworked (docs/essay-brief.md).
   A stage's third menu row showing the next list item ("Hmm...") is the original's behaviour.
   Tour 2 (work/qa/tour2, 48 stages x picks 1-3, 2026-12-06): fixed word-list names (read in place by index:
   pinned at their addresses), stateless tail return (menu tails jump back to a NUL), picture-scene prompt
   0x80150010, born card layout (20-byte line buffers). Open: essay pass 2 (docs/essay2-brief.md), leftover
   pictures (docs/leftover-gfx-brief.md), essay doodles (vector, source unknown).
   Tours 3-4 (headless native PCSX-Redux, ~1 h for 144 runs; work/qa/tour4): essay pass 3, leftover pictures 2,
   font G (read as 6) and m/w/M/W (filled solid) fixed, creature card "came from <place>"; all verified in tour 4
   (docs/verify4-brief.md). Boot route work/qa/ng_house.txt uses "up" on the title (native emulator timing).
   Tour 5 (work/qa/tour5, 2026-12-07): leftover pictures pass 3 (gfx.py poly=, fmv.py track=/smear=/radial=;
   docs/leftover3-brief.md) and essay doodles (tools/doodle.py: TODxxF.AZ = one LZW stream, EXE みたヨ stamp)
   verified; "Workout?" whole. Doodle frames not captured: T21 Shiny, T40 Rock/Pa-per (shots every 50 frames).
   Open, cosmetic: faint ghost strokes in the yellow cloud (rec48-p2 f2800, "Someone's talking about me"),
   tiny 荷 remnant dash under BAG.
7. Emulator: QA runs on the shared native build ~/develop/tools/pcsx-redux (tools/redux link), -no-ui, no window.
8. Final Japanese scan (2026-12-07, work/scan/final): every disc file and unpacked entry, build vs original
   (jp_left --orig). Found and fixed: penguin karaoke lyrics (12 lines, EXE 0x800163E8, table 0x80119A24, drawn
   by 0x8002C0C0, wipe 0x80048594; English at the exact Japanese lengths), Balloon Man ticker bulletin
   0x800165C4 (sprintf at 0x8004795C -> rewritten ticker), RAN "Current ranking:" (blank number cells kept on
   cells 8-11), memory-card title prefix 0x80015300 (full-width ＳＥＧＡＲＥ００⇒ＰＬＡＹＥＤ００：００：００⇒, digit
   offsets 12/30/36/42 unchanged). Left on purpose: font/kana lookup tables, mini-game name-entry kana, ERROR:
   debug printf, data noise (text/jp_known/). Everything else that hits is pixel/video/audio noise. Script:
   no Japanese in English column, check_decoder ok. Gate: tools/jp_scan.sh. Not yet seen in-game: the Balloon
   Man bulletin.
   Karaoke verified in-game (work/qa/karaoke, all 3 songs): event warp
   `WARP_ARGS="--var AT=0x800c61ba --var SONG=0..2" tools/debug/warp.sh 1 OUT 8000` (warp.lua AT = args of a
   script 0302 event call; stops the circle mash, which quits the karaoke). Each song = 4 lines read BOTTOM-UP
   from table 0x80119A24 (song 0 = EXE lines 12..9, ending on the "penguin kakaka" refrain). Fixed: the
   "Quit" label (0x80150428) left stale cells ("Quitag"): 3-cell labels drawn by 0x80045F8C need 6 chars.
9. User playtest (2026-12-08, IMG_5741): Mom Quest status label ママクエチュウ -> MOM QUEST ON. It sits in the UI
   sheet SGRTIMAZ.BIN entry 7 (4bpp texture inside a 16-bit TIM, VRAM 704,256; box x136-247 y208-223), which
   every TIM scan missed because they decoded it as 16-bit (asciifont.patch_ui_sheet; verified in house VRAM).
   UI-sheet pass (2026-12-08): every SGRTIMAZ entry viewed as 4bpp (entry 6 = palette data). Small labels redrawn
   with pixel fonts by palette index (tools/uisheet.py, text/gfx/UI.tsv): DANGER, PAL, MOUNTAIN, CRAB x2, BALL,
   TAKOYAKI, ¥300, GOLDFISH, CANDY!, NO PEE, ONE WAY. Mini-game cards via gfx (text/gfx/BDGAME.tsv, TAZ = one
   LZW TIM): MONTT ちびゲーム -> MINI-GAME (logo kept), RANTT rules card -> HOW TO CLEAR / GOAL reached = CLEAR!.
   Checked on the built disc + boot; none seen in-game yet (no warp to those scenes).
   Mom Quest letter quiz (2026-12-08): entry 8 kana tiles くにえどら っやすき are the quiz letters (icon table
   0x80113300 sprites 269-277, prompts script 800c8866..88f0). Redrawn as letters (uisheet font "tile") spelling
   READ MORE CANE CANDY with the same letter sharing as やきにく どらやき えにっき えにっくす; prompts changed to match.
   Not seen in-game (Mom Quest not warped).
   Still Japanese: textures on 3D house trinket models (EXE model banks 0x8008399c / 0x800e38a8, GsLinkObject ids
   bank<<12|part): bank 0 part 13 circled ひ (sheet 3), part 142 万, part 237 不足 NO; bank 1 part 22 デテ, part 23
   重( ). A read-watch tour (tools/debug/objwatch.lua) saw parts 13 and 237 drawn as the house loads (rec23/30/31),
   never squarely on camera. Entry 2 リサイ.. is used by no model found. Not translated: meaning needs the object.

## Open questions
- Save title 0x80015300 (+ ASCII mood suffix 0x80015334..) and 0x80015388 kept byte layout; verify on a real
  save that the BIOS card manager shows the title (ASCII suffix rendering unverified).
- MON mini-game kana word tables (0x81a0..) are gameplay data, left Japanese.
