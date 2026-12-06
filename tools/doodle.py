"""Essay-card doodles: 1-bit line drawings, one animation frame per bit-plane of a 4bpp image.
Format: u16 width, u16 height, u32 frames (3), then width*height 4bpp pixels; frame k = bit k+1 of each pixel
(bit 0 is drawn over at run time). Stored as the first entry of each stage's TODxxF.AZ pack (80x80) and LZW
compressed in the EXE (the みたヨ stamp, 120x80 at 0x80118954).

Spec rows live in text/gfx/<DIR>.tsv like pictures (image = TODxxF.AZ/000, or 80118954 in text/gfx/EXE.tsv):
box = x,y,w,h cleared in every frame; english drawn white in each frame (lines split by {n}) with the ExtraBold font, centred in box (or opts to=x,y,w,h); opts size=N, wobble (shift alternate frames 1 px, like the
boiling line art), erase=x,y,w,h;... (extra rects to clear), frames=1,2 (only these frames, 1-based), bold=N
(extra stroke px, default 0), font=hand (thin; default ExtraBold).

doodle.py grid DIR IMAGE OUT.png      frames at 4x with a 10 px grid
doodle.py preview DIR IMAGE OUT.png   original | redrawn frames
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import gfx, lzw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE_DOODLES = {'80118954': 0x80118954 - 0x8000F800}  # EXE file offset of the LZW block (u32 size first)


def is_doodle(b):
    if len(b) < 8 or b[:4] == b'\x10\0\0\0':
        return False
    w, h, n = struct.unpack_from('<HHI', b)
    return 8 <= w <= 512 and 8 <= h <= 256 and 1 <= n <= 3 and len(b) >= 8 + w * h // 2


def load(b):
    w, h, n = struct.unpack_from('<HHI', b)
    px = np.frombuffer(b, np.uint8, w * h // 2, 8)
    nib = np.empty(w * h, np.uint8)
    nib[0::2], nib[1::2] = px & 15, px >> 4
    return w, h, n, nib.reshape(h, w)


def save(b, nib):
    h, w = nib.shape
    f = nib.reshape(-1)
    return b[:8] + (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes() + b[8 + w * h // 2:]


def rect(s):
    return [int(v) for v in s.split(',')]


def redraw(b, rows):
    w, h, n, nib = load(b)
    nib = nib.copy()
    for r in rows:
        boxes = [rect(r['box'])] + [rect(x) for x in r['opts'].get('erase', '').split(';') if x]
        ks = [int(f) - 1 for f in r['opts']['frames'].split(',')] if 'frames' in r['opts'] else range(n)
        for k in ks:
            bit = np.uint8(1 << (k + 1))
            for x, y, bw, bh in boxes:
                nib[y:y + bh, x:x + bw] &= ~bit
        if r['en'] in ('', '-'):
            continue
        tx, ty, tw, th = rect(r['opts'].get('to', r['box']))
        lines = r['en'].split('{n}')
        size = int(r['opts'].get('size', 0)) or max(8, min(th // len(lines), 16))
        font = ImageFont.truetype(gfx.FONTS[r['opts'].get('font', '')], size)
        while size > 8 and max(font.getlength(l) for l in lines) + 2 * int(r['opts'].get('bold', 0)) > tw:
            size -= 1; font = ImageFont.truetype(gfx.FONTS[r['opts'].get('font', '')], size)
        lh = size + 2 * int(r['opts'].get('bold', 0))
        for k in ks:
            im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
            dx = (k % 2) if 'wobble' in r['opts'] else 0
            top = ty + (th - lh * len(lines)) // 2 - int(size * 0.12)
            for i, l in enumerate(lines):
                d.text((tx + dx + (tw - font.getlength(l)) / 2, top + i * lh), l, font=font, fill=255,
                       stroke_width=int(r['opts'].get('bold', 0)), stroke_fill=255)  # line art is ~2 px thick
            ink = np.array(im) >= 110
            nib[ink] |= np.uint8(1 << (k + 1))
    return save(b, nib)


def apply(d, image, b):
    rows = [r for r in gfx.load_spec(d).get(image, []) if r['en']]
    return (redraw(b, rows) if rows else None), []


def exe_patch(exe):
    """Redraw EXE doodles in place (text/gfx/EXE.tsv). -> errors."""
    errs = []
    for image, rows in gfx.load_spec('EXE').items():
        rows = [r for r in rows if r['en']]
        if not rows:
            continue
        o = EXE_DOODLES[image]
        b, end = lzw.decode(exe[o:])
        nb = lzw.encode(redraw(b, rows))
        if len(nb) > end:
            errs.append(f'EXE doodle {image}: {len(nb)} bytes, slot {end}'); continue
        exe[o:o + end] = nb + bytes(end - len(nb))
    return errs


def frames_png(b, scale=4, grid=False):
    w, h, n, nib = load(b)
    im = Image.new('RGB', ((w + 4) * n * scale, h * scale), (60, 0, 60))
    for k in range(n):
        f = Image.fromarray(((nib >> (k + 1) & 1) * 255).astype(np.uint8)).convert('RGB').resize((w * scale, h * scale), 0)
        if grid:
            d = ImageDraw.Draw(f)
            for g in range(0, max(w, h), 10):
                d.line([(g * scale, 0), (g * scale, h * scale)], fill=(200, 0, 0) if g % 50 else (0, 200, 0))
                d.line([(0, g * scale), (w * scale, g * scale)], fill=(200, 0, 0) if g % 50 else (0, 200, 0))
        im.paste(f, (k * (w + 4) * scale, 0))
    return im


def source(d, image):
    if d == 'EXE':
        exe = open(os.path.join(ROOT, 'work', 'disc', 'SLPM_862.30'), 'rb').read()
        return lzw.decode(exe[EXE_DOODLES[image]:])[0]
    return open(gfx.unpacked(d, image), 'rb').read()


if __name__ == '__main__':
    cmd, d, image, out = sys.argv[1:5]
    b = source(d, image)
    if cmd == 'grid':
        frames_png(b, grid=True).save(out)
    else:
        a, c = frames_png(b, 3), frames_png(apply(d, image, b)[0] or b, 3)
        im = Image.new('RGB', (a.width, a.height * 2 + 6)); im.paste(a, (0, 0)); im.paste(c, (0, a.height + 6)); im.save(out)
