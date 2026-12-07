# Segare Ijiri (PS1, SLPM-86230) English translation

- Read `docs/status.md` (progress), `docs/decisions.md` (rulings), `glossary.md` before working.
- Original disc: `rom/` (sha1 in rom.sha1, never commit). Build output: `build/`.
- Python: `python3` for tools, `.venv/bin/python` when capstone/Pillow are needed (`tools/dis.sh`).

## Commands
- Extract disc files: `python3 tools/disc.py "rom/Segare Ijiri (Japan) (Track 1).bin" x work/disc`
- Unpack packs: `python3 tools/unpack_all.py work/disc work/unpacked`
- Re-extract EXE strings (keeps English): `python3 -X utf8 tools/extract_exe.py`
- Leftover-Japanese gate (EXE + mini-games; intended runs in text/jp_known/): `tools/jp_scan.sh` (exit 1 = found)
- Build: `python3 tools/build.py` (`--marker` = string ids) -> `build/Segare Ijiri (English) (Track 1).bin`,
  cue `build/Segare Ijiri (English).cue` (Track 2/3 symlinked from rom/).
- Boot/QA: `CUE=$PWD/build/...cue tools/run.sh $PWD/work/qa/NAME --route work/qa/r1.txt --frames 2600 --shot-every 150`
  (headless native PCSX-Redux shared at ~/develop/tools/pcsx-redux: `ln -s ~/develop/tools/pcsx-redux tools/redux`;
  OpenBIOS; scratch memory card work/qa/card1.mcd). Full tour: `tools/debug/tour.sh OUT "1 2 3"`.
- FMV checks: `python3 tools/ds_run.py OUT --route work/qa/ng_house.txt --frames 6000 --every 30` (headless
  DuckStation regtest at ~/develop/tools/duckstation, plays MDEC clean where PCSX-Redux glitches; no Lua).
  Any video: `.venv/bin/python tools/ds_fmv.py OUT T18/T1801.STR` (or `--all`), checks replaced frames.
- Warp to a stage: `tools/debug/warp.sh REC OUTDIR [FRAMES]` (REC 1..48 = stage menu records; first run per build
  makes the house savestate). Tour: work/qa/tour/recNN.
- VRAM/RAM from a savestate: `.venv/bin/python tools/state_vram.py STATE PREFIX [PNG]`.

## Engine facts
- Text = Shift-JIS, renderer draws strlen/2 16-px cells. English = ASCII; each cell holds two 8x16 letters
  (glyph hook). A Shift-JIS symbol (○△□＊, 鳩=♥, 上下=▲▼) must start a cell; build pads.
- `{01}` in strings = line break. `空` = blank glyph. Custom ligature glyphs on 出戸等部解壱死様菜宇堕米戻終有嫌歩運図後回.
- Font texture: SGRTIMAZ.BIN entry 1 (VRAM 704,0), 256 glyphs max (lookup loop caps at 0x100).
