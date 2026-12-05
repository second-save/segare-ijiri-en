# FMV text survey brief - Segare Ijiri (PS1)

You find the Japanese text shown in the game's videos. Read-only work: you write one TSV file, nothing else.
Do all the work yourself; do not dispatch subagents. No builds, no emulator, no commits.

Game: Segare Ijiri (Enix 1999), absurd toy: giraffe Mom and her son Sonny (yellow arrow head). See `glossary.md`.

## Input
- Contact sheets `work/fmv/sheets/sheetNNN.png` (named in your dispatch): every 10th frame of each video,
  each thumbnail labelled `DIR/VIDEO.STR#frame`.
- Full frames: `work/fmv/frames/DIR/VIDEO.STR[0][NNN].jpg` (NNN = 3-digit frame index, 320x240).

## Do
1. Read each sheet. For every video whose thumbnails show Japanese text (captions, title cards, signs, big
   stylized words, speech-balloon text), open full frames to read the text exactly and to find the exact
   first and last frame it is on screen (check frames between the sampled ones; read few images: bisect).
2. Ignore text that is only tiny unreadable art detail, and text already in English/romaji.

## Output: `work/fmv/survey/<your sheets, e.g. 000-008>.tsv`, one row per text block
`VIDEO<TAB>first<TAB>last<TAB>x,y,w,h<TAB>motion<TAB>style<TAB>japanese<TAB>english_draft`
- VIDEO = `DIR/NAME.STR`; first/last = frame indexes (inclusive).
- box = loose box around the text in 320x240 pixels, at its largest extent while on screen.
- motion: `still` (the whole frame is a held picture: text and background don't move), `static-text` (text
  stays put but the background behind it moves/animates), `moving` (the text itself moves, zooms or animates
  in), and add `+fade` if it fades in or out.
- style: short, e.g. `red outlined caption`, `pink 3D title letters`, `white text on black`.
- japanese: exact text, line breaks as `{n}`.
- english_draft: a natural, short English line in the game's deadpan, silly voice (Mom = casual and smug),
  keeping puns working in English; names from glossary.md.
A video with no text at all: one row `VIDEO<TAB>none`.

## Report (final message, short)
Number of videos with text / none, and anything odd (text you couldn't read, very long animated sequences).
