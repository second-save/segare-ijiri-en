"""Small Japanese labels in the UI sheets (SGRTIMAZ.BIN entries: 16-bit TIMs holding 4bpp textures, CLUTs kept
elsewhere): redrawn by palette index with crisp pixel fonts, since they are 5-10 px tall.

Spec text/gfx/UI.tsv, one row per label:
    entry<TAB>x,y,w,h<TAB>bg<TAB>ink<TAB>font<TAB>japanese<TAB>english
  box  = area filled with index bg (the Japanese is erased), English centred in it with index ink
  font = 3x5 (caps, digits, ¥ - ! .), 5x7 (the caps in F57), or tile (one 5x7 letter doubled, shaded);
  english lines split by {n}
uisheet.py preview OUT.png   before | after of every row (stand-in palette)"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, 'text', 'gfx', 'UI.tsv')

F35 = {  # 3x5, rows top to bottom
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['###', '#..', '#..', '#..', '###'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['###', '#..', '#.#', '#.#', '###'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['###', '.#.', '.#.', '.#.', '###'], 'J': ['..#', '..#', '..#', '#.#', '###'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#.#', '###', '###', '#.#', '#.#'], 'N': ['##.', '#.#', '#.#', '#.#', '#.#'],
    'O': ['###', '#.#', '#.#', '#.#', '###'], 'P': ['###', '#.#', '###', '#..', '#..'],
    'Q': ['###', '#.#', '#.#', '###', '..#'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['###', '#..', '###', '..#', '###'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'],
    'W': ['#...#', '#...#', '#.#.#', '#.#.#', '.#.#.'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    '0': ['###', '#.#', '#.#', '#.#', '###'], '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['###', '..#', '###', '#..', '###'], '3': ['###', '..#', '###', '..#', '###'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '###', '..#', '###'],
    '6': ['###', '#..', '###', '#.#', '###'], '7': ['###', '..#', '..#', '..#', '..#'],
    '8': ['###', '#.#', '###', '#.#', '###'], '9': ['###', '#.#', '###', '..#', '###'],
    '¥': ['#.#', '.#.', '###', '.#.', '.#.'], '-': ['...', '...', '###', '...', '...'],
    '!': ['.#.', '.#.', '.#.', '...', '.#.'], '.': ['...', '...', '...', '...', '.#.'],
    ' ': ['..', '..', '..', '..', '..'],
}

F57 = {
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'B': ['####.', '#...#', '#...#', '####.', '#...#', '#...#', '####.'],
    'C': ['.###.', '#...#', '#....', '#....', '#....', '#...#', '.###.'],
    'D': ['####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'F': ['#####', '#....', '#....', '####.', '#....', '#....', '#....'],
    'G': ['.###.', '#...#', '#....', '#.###', '#...#', '#...#', '.####'],
    'H': ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'I': ['.###.', '..#..', '..#..', '..#..', '..#..', '..#..', '.###.'],
    'K': ['#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#'],
    'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#'],
    'O': ['.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'P': ['####.', '#...#', '#...#', '####.', '#....', '#....', '#....'],
    'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
    'S': ['.####', '#....', '#....', '.###.', '....#', '....#', '####.'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'U': ['#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#'],
    'Y': ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
    '-': ['.....', '.....', '.....', '#####', '.....', '.....', '.....'],
    '!': ['..#..', '..#..', '..#..', '..#..', '..#..', '.....', '..#..'],
    ' ': ['...'] * 7,
}


def glyph(font, ch):
    return (F57 if font == '5x7' else F35)[ch]


def render(font, text):
    """-> rows of '#'/'.' for one line, 1-px gaps."""
    gs = [glyph(font, c) for c in text]
    h = len(gs[0])
    return [''.join(('.' if i else '') + g[y] for i, g in enumerate(gs)) for y in range(h)]


def load_spec(path=SPEC):
    rows = []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        if not line.strip() or line.startswith('#'):
            continue
        e, box, bg, ink, font, jp, en = line.rstrip('\n').split('\t')
        rows.append((n, int(e), tuple(map(int, box.split(','))), int(bg), int(ink), font, jp, en))
    return rows


def apply(blobs):
    """blobs: decoded SGRTIMAZ entries (bytes); returns the list with the spec rows drawn."""
    out = [bytearray(b) for b in blobs]
    rows = load_spec()
    if os.environ.get('UI_MARK'):  # debug: extra rows (English '-' = fill only), e.g. to spot where a texture shows
        rows += load_spec(os.environ['UI_MARK'])
    for n, e, (x, y, w, h), bg, ink, font, jp, en in rows:
        t = out[e]

        def put(px, py, v):
            o = 20 + py * 128 + px // 2
            t[o] = (t[o] & 0xF0 | v) if px % 2 == 0 else (t[o] & 0x0F | v << 4)
        if en in ('-', '#'):  # '-' fill with bg; '#' checkerboard bg/ink (debug marker)
            for py in range(y, y + h):
                for px in range(x, x + w):
                    put(px, py, ink if en == '#' and (px + py) % 2 else bg)
            continue
        if font == 'tile':  # Mom Quest letter tiles: 5x7 doubled, body ink, highlight 1 up-left, shadow down-right
            big = [''.join(c * 2 for c in r) for r in glyph('5x7', en) for _ in (0, 1)]
            sh = 0 if bg == 3 else 3  # red tiles shade with 0, green ones with 3 (as the kana did)
            for py in range(y, y + h):
                for px in range(x, x + w):
                    put(px, py, bg)
            ox, oy = x + (w - 10) // 2 - 1, y + (h - 14) // 2 - 1
            on = lambda i, j: 0 <= j < 14 and 0 <= i < 10 and big[j][i] == '#'
            for j in range(15):
                for i in range(11):
                    if on(i, j):
                        put(ox + i, oy + j, 1 if not on(i - 1, j - 1) and (not on(i - 1, j) or not on(i, j - 1)) else ink)
                    elif on(i - 1, j - 1):
                        put(ox + i, oy + j, sh)
            continue
        lines = [render(font, l) for l in en.split('{n}')]
        lh = len(lines[0])
        tw, th = max(len(l[0]) for l in lines), len(lines) * lh + (len(lines) - 1)
        assert tw <= w and th <= h, f'UI.tsv line {n}: "{en}" is {tw}x{th}, box {w}x{h}'
        for py in range(y, y + h):
            for px in range(x, x + w):
                put(px, py, bg)
        ty = y + (h - th + 1) // 2
        for l in lines:
            lx = x + (w - len(l[0]) + 1) // 2
            for dy, r in enumerate(l):
                for dx, c in enumerate(r):
                    if c == '#':
                        put(lx + dx, ty + dy, ink)
            ty += lh + 1
    return [bytes(b) for b in out]


def preview(out):
    import numpy as np
    from PIL import Image
    sys.path.insert(0, os.path.dirname(__file__))
    import tim
    PAL = np.array([(0, 0, 0), (255, 255, 255), (0, 0, 255), (255, 0, 0), (0, 200, 0), (255, 200, 0), (255, 0, 255),
                    (0, 255, 255), (128, 128, 128), (128, 0, 0), (0, 128, 0), (0, 0, 128), (128, 128, 0), (128, 0, 128),
                    (0, 128, 128), (200, 200, 200)], np.uint8)  # stand-in: CLUTs are elsewhere
    blobs = [open(os.path.join(ROOT, 'work', 'unpacked', 'SGRTIMAZ.BIN', f'{e:03d}.bin'), 'rb').read() for e in range(11)]
    new = apply(blobs)
    tiles = []
    for n, e, (x, y, w, h), *_ in load_spec():
        pair = []
        for b in (blobs[e], new[e]):
            pix = tim.parse(b)[3]
            a = np.frombuffer(pix, np.uint8).reshape(256, 128)
            I = np.stack([a & 15, a >> 4], 2).reshape(256, 256)
            x0, y0 = max(0, x - 4), max(0, y - 4)
            pair.append(Image.fromarray(PAL[I[y0:y + h + 4, x0:x + w + 4]]))
        t = Image.new('RGB', (pair[0].width * 2 + 2, pair[0].height), (60, 60, 60))
        t.paste(pair[0], (0, 0)); t.paste(pair[1], (pair[0].width + 2, 0))
        tiles.append(t.resize((t.width * 5, t.height * 5), Image.NEAREST))
    S = Image.new('RGB', (max(t.width for t in tiles), sum(t.height + 6 for t in tiles)), (30, 30, 30))
    yy = 0
    for t in tiles:
        S.paste(t, (0, yy)); yy += t.height + 6
    S.save(out)


if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        preview(sys.argv[2])
