# Segare Ijiri (PlayStation): English translation

An unofficial fan translation of Enix's 1999 PlayStation game *Segare Ijiri* (せがれいじり, SLPM-86230), the
surreal "poke your son" game. The patch holds no game data: you need your own copy of the Japanese disc.

![Opening movie](docs/media/movie.gif)

| | |
|---|---|
| ![Title](docs/media/title.png) | ![Opening](docs/media/opening.png) |
| ![Mom](docs/media/mom.png) | ![House](docs/media/house.png) |
| ![Essay prompt](docs/media/voice.png) | ![Essay reels](docs/media/reels.png) |
| ![Essay answer](docs/media/answer.png) | ![Movie](docs/media/movie.png) |

## Translation status

| Part | Status |
|---|---|
| Mom's lines, essay reels and answers, stage text | English (about 2,500 lines) |
| Menus, settings, memory card screens, news ticker | English |
| Mini-games | English |
| Penguin karaoke lyrics | English, timed to the original sing-along wipe |
| Staff credits | English, Western name order |
| Text drawn as pictures (menus, banners, signs, title cards) | English |
| Text inside movies | English in all 72 videos that have any |
| Voices | Japanese, unsubtitled (as in the original) |
| The せがれいじり logo, lettering on 3D models and painted art, a few small trinket textures | Japanese |

せがれ is "Sonny" throughout: it's what Mom calls him.

## Patching

Download the release zip: one xdelta patch plus `README.txt` with step-by-step instructions. Only Track 1
changes. Apply the patch to Track 1 with any xdelta3 patcher (Delta Patcher, xdelta UI, or
`xdelta3 -d -B 1073741824 -s ORIGINAL PATCH OUTPUT`), put the result in place of Track 1 under the original file
name, and load your original `.cue`. A single-`.bin` dump won't work.

Base image ([Redump](http://redump.org/), BIN/CUE, three tracks):

| Track | File | Size | CRC32 | SHA-1 |
|---|---|---|---|---|
| 1 | Segare Ijiri (Japan) (Track 1).bin | 660,984,912 | 2f4d3237 | 5e164cd05f707c6eb1726c65e83523895d6d4973 |
| 2 | Segare Ijiri (Japan) (Track 2).bin | 5,821,200 | 33b07dec | 79ce8519926a61697ca0a4ef86c7cf55f4399e76 |
| 3 | Segare Ijiri (Japan) (Track 3).bin | 38,572,800 | d44acde8 | 9745001bde0104e1a0d03c8c53d84630197bddb8 |

The patched Track 1's hashes are in the zip's README.

Tested in DuckStation and PCSX-Redux. Start from a cold boot: savestates made before patching keep the old code
and won't show the translation.

## Known issues

- A few movie frames with English text are blockier than the rest: they were already at their size limit.
- Lettering on 3D models, painted art and a few small trinket textures in the house is still Japanese.

## Building from source

Needs Python 3 (with numpy and Pillow for the graphics), `xdelta3`, jPSXdec for the movies, and the original
disc in `rom/` (hashes in `rom.sha1`).

    python3 tools/disc.py "rom/Segare Ijiri (Japan) (Track 1).bin" x work/disc
    python3 tools/unpack_all.py work/disc work/unpacked
    .venv/bin/python tools/build.py        # -> build/Segare Ijiri (English).cue
    tools/jp_scan.sh                       # leftover-Japanese gate, must exit 0
    .venv/bin/python tools/make_patch.py   # -> build/release

How it works: `docs/re/` and `docs/status.md` (text engine and glyph hook, scene-script codec, graphics and
movie redraws).

## Credits

- Translation, hacking and testing: Antoine Clerc-Renaud.
- Made with the help of AI (Anthropic's Claude) for reverse engineering, tools, translation drafts and review.
- Fonts: [Spleen](https://github.com/fcambus/spleen) by Frederic Cambus (BSD 2-Clause),
  [M+ Rounded 1c](https://github.com/coz-m/MPLUS_FONTS) by the M+ FONTS Project (SIL OFL 1.1).

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)

*Segare Ijiri* belongs to Enix (now Square Enix) and its other rights holders. This is an unofficial,
non-commercial fan work, not affiliated with or endorsed by them. No pre-patched images, please.

## Licence

Tools and docs: MIT (see LICENSE). Fonts: their own licences (`font/`). The game itself is not included.
