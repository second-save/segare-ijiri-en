"""8x16 ASCII glyphs (0x20-0x7F) from Spleen 8x16 (font/spleen-8x16.bdf, BSD-2), emboldened to match the
game's thick kana. Written into the main font texture (SGRTIMAZ.BIN entry 1, a 16-bit TIM holding 4bpp
glyphs at VRAM 704,0): ASCII code c sits at half-cell (c-0x20), 32 half-cells (8 px) per 16-px row band,
so bands 0-2 (the first 48 kana glyphs) are replaced."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BDF = os.path.join(ROOT, 'font', 'spleen-8x16.bdf')
INK = 1  # palette index the game's glyphs use


def load_bdf(path=BDF):
    glyphs, cur, rows = {}, None, None
    for line in open(path, encoding='latin1'):
        p = line.split()
        if not p:
            continue
        if p[0] == 'ENCODING':
            cur = int(p[1])
        elif p[0] == 'BITMAP':
            rows = []
        elif p[0] == 'ENDCHAR':
            glyphs[cur] = rows; rows = None
        elif rows is not None:
            rows.append(int(p[0], 16))
    return glyphs


def bold(rows):
    # widen strokes rightwards, but never into column 7 (keeps a 1-px gap between letters)
    return [(r | (r >> 1)) & 0xFE for r in rows]


# Spleen's bold G reads as a 6 at game size (QA): a G with a top arm, a short inner bar and no middle row
G_ROWS = [int(r.replace('.', '0').replace('#', '1'), 2) for r in
          '........ ........ .######. ###..##. ###..... ###..... ###..... ###.###. ###..##. ###..##. ###..##. '
          '.######. ........ ........ ........ ........'.split()]


def glyph_rows(ch, glyphs):
    if ch == 'G':
        return G_ROWS
    rows = glyphs.get(ord(ch), glyphs[32])
    return bold(rows) if ch not in ' mwMW' else rows  # three-stroke letters fill solid when emboldened


def patch_texture(tim):
    """tim: bytes of the 16-bit TIM (header 20 bytes, 64 halfwords x 256 rows). Returns patched bytes."""
    t = bytearray(tim)
    base, stride = 20, 128
    glyphs = load_bdf()
    for c in range(0x20, 0x80):
        g = c - 0x20
        hx, band = g % 32, g // 32
        rows = glyph_rows(chr(c), glyphs) if c < 0x7F else [0] * 16
        for y in range(16):
            r = rows[y]
            o = base + (band * 16 + y) * stride + hx * 4
            for k in range(4):  # 4 bytes = 8 pixels, low nibble first
                lo = INK if r & (0x80 >> (2 * k)) else 0
                hi = INK if r & (0x80 >> (2 * k + 1)) else 0
                t[o + k] = lo | hi << 4
    return bytes(t)


if __name__ == '__main__':
    g = load_bdf()
    for ch in 'Ag,':
        for r in glyph_rows(ch, g):
            print(''.join('#' if r & (0x80 >> i) else '.' for i in range(8)))
        print()
