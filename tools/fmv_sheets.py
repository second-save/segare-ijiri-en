"""Contact sheets of decoded FMV frames for triage: fmv_sheets.py FRAMES_DIR OUT_DIR [STEP]
Every STEP-th frame (default 10) of every video, 160x120 thumbnails, 8 per row, labelled VIDEO#frame;
videos are packed into sheets of at most 48 thumbnails (a video never spans two sheets unless it alone is longer)."""
import os, re, sys
from PIL import Image, ImageDraw

W, H, COLS, PER = 160, 120, 8, 48


def videos(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            m = re.match(r'(.+?)\[0\]\[(\d+)\]\.(jpg|png)$', f)
            if m:
                key = os.path.relpath(os.path.join(d, m.group(1)), root)
                out.setdefault(key, []).append((int(m.group(2)), os.path.join(d, f)))
    return {k: sorted(v) for k, v in sorted(out.items())}


def main():
    root, out = sys.argv[1], sys.argv[2]
    step = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    os.makedirs(out, exist_ok=True)
    sheets, cur = [], []
    for name, frames in videos(root).items():
        pick = [(name, n, p) for n, p in frames[::step]]
        if cur and len(cur) + len(pick) > PER:
            sheets.append(cur); cur = []
        cur += pick
        while len(cur) > PER:
            sheets.append(cur[:PER]); cur = cur[PER:]
    if cur:
        sheets.append(cur)
    for i, items in enumerate(sheets):
        rows = (len(items) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * W, rows * (H + 12)), (40, 40, 40))
        dr = ImageDraw.Draw(im)
        for j, (name, n, p) in enumerate(items):
            x, y = j % COLS * W, j // COLS * (H + 12)
            im.paste(Image.open(p).convert('RGB').resize((W, H)), (x, y + 12))
            dr.text((x + 2, y), f'{name.replace(os.sep, "/")}#{n}', fill=(255, 255, 0))
        im.save(os.path.join(out, f'sheet{i:03d}.png'))
    print(f'{len(sheets)} sheets')


if __name__ == '__main__':
    main()
