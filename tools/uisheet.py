"""Small Japanese labels in the UI sheets (SGRTIMAZ.BIN entries: 16-bit TIMs holding 4bpp textures, CLUTs kept
elsewhere): redrawn by palette index with crisp pixel fonts, since they are 5-10 px tall.

Spec text/gfx/UI.tsv, one row per label:
    entry<TAB>x,y,w,h<TAB>bg<TAB>ink<TAB>font<TAB>japanese<TAB>english
  box  = area filled with index bg (the Japanese is erased), English centred in it with index ink
  font = 3x5 (caps, digits, ¥ - ! .) or 5x7 (the caps in F57); english lines split by {n}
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


def load_spec():
    rows = []
    for n, line in enumerate(open(SPEC, encoding='utf-8'), 1):
        if not line.strip() or line.startswith('#'):
            continue
        e, box, bg, ink, font, jp, en = line.rstrip('\n').split('\t')
        rows.append((n, int(e), tuple(map(int, box.split(','))), int(bg), int(ink), font, jp, en))
    return rows


def apply(blobs):
    """blobs: decoded SGRTIMAZ entries (bytes); returns the list with the spec rows drawn."""
    out = [bytearray(b) for b in blobs]
    for n, e, (x, y, w, h), bg, ink, font, jp, en in load_spec():
        t = out[e]

        def put(px, py, v):
            o = 20 + py * 128 + px // 2
            t[o] = (t[o] & 0xF0 | v) if px % 2 == 0 else (t[o] & 0x0F | v << 4)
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
