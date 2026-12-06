"""Redraw Japanese text baked into TIM images (story panels, cards, signs).

Spec: text/gfx/<DIR>.tsv, one row per text block, blocks of one image applied in order:
    image<TAB>box<TAB>color<TAB>japanese<TAB>english<TAB>opts
  image  = PACK.BIN/NNN (under work/unpacked/<DIR>/)
  box    = x,y,w,h in image pixels, a loose box round the Japanese block (erased)
  color  = text colour: white black red yellow blue green pink orange purple brown gray, or RRGGBB
  japanese / english: lines split by {n}; english empty = leave the block alone; '-' = erase only
  opts   = space-separated: to=x,y,w,h (draw English here instead of box), align=l|c|r, valign=t|c|b,
           size=N (font px), outline=RRGGBB|none (default: detected), shadow (soft dark shadow),
           tol=N (colour distance for text pixels, default 60), pad=N (erase margin, default 3),
           font=hand (thinner font),
           poly=x,y,x,y,... (text is detected and erased only inside this polygon: keeps a same-colour border)

gfx.py grid TIM OUT.png                    2x view with a 20 px coordinate grid (for writing boxes)
gfx.py preview DIR [IMAGE..] --out O.png   original | redrawn pairs for the rows of text/gfx/DIR.tsv
gfx.py check DIR                           every row parses, every box finds text, every English fits,
                                           every image has rows or a 'none' line (IMAGE<TAB>none)
gfx.py todo DIR                            images with no rows and no 'none' line yet
Images keep their palette: new pixels map to the nearest existing CLUT colour.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import tim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {'': os.path.join(ROOT, 'font', 'MPLUSRounded1c-ExtraBold.ttf'),
         'hand': os.path.join(ROOT, 'font', 'MPLUSRounded1c-Medium.ttf')}
NAMED = {'white': (248, 248, 248), 'black': (0, 0, 0), 'red': (232, 32, 32), 'yellow': (248, 232, 0),
         'blue': (24, 48, 232), 'green': (32, 200, 32), 'pink': (248, 120, 184), 'orange': (248, 136, 0),
         'purple': (152, 48, 200), 'brown': (120, 64, 16), 'gray': (128, 128, 128)}
MIN_SIZE = 10


def unpacked(d, image):
    return os.path.join(ROOT, 'work', 'unpacked', d, image + '.bin')


def load(b):
    mode, clut, _, _ = tim.parse(b)
    bpp = (4, 8, 16, 24)[mode & 3]
    im = np.array(tim.decode(b).convert('RGB'))
    pal = None
    if clut and bpp < 16:
        n = min(16 if bpp == 4 else 256, clut[2], len(clut[4]) // 2)  # short CLUTs exist (64 colours)
        pal = np.array([tim.rgb(struct.unpack_from('<H', clut[4], 2 * i)[0])[:3] for i in range(n)])
    return im, pal, bpp


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def inpaint(im, mask, iters=300):
    """Fill masked pixels by diffusion from the unmasked border."""
    f = im.astype(np.float32)
    fill = np.where(mask[..., None], 0, f)
    have = ~mask
    nb = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for _ in range(iters):
        hv = have.astype(np.float32)
        s = sum(np.roll(np.roll(fill * hv[..., None], dy, 0), dx, 1) for dy, dx in nb)
        c = sum(np.roll(np.roll(hv, dy, 0), dx, 1) for dy, dx in nb)
        new = s / np.maximum(c, 1)[..., None]
        fill = np.where(mask[..., None] & (c[..., None] > 0), new, fill)
        have = have | (mask & (c > 0))
        if have.all():
            pass
    return fill.clip(0, 255).astype(np.uint8)


def bbox(m):
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


def parse_color(s):
    s = s.strip().lower()
    if s in NAMED:
        return NAMED[s]
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def text_pixels(im, box, hint, tol, clip=None):
    """Pixels of the block's text colour inside box: the commonest colour near the hint, +- tol."""
    x, y, w, h = box
    sub = im[y:y + h, x:x + w]
    sub = (sub[clip[y:y + h, x:x + w]] if clip is not None else sub).reshape(-1, 3).astype(np.int32)
    d = np.sqrt(((sub - np.array(hint)) ** 2).sum(1))
    near = sub[d < 130]
    ref = np.array(hint)
    if len(near):
        v, c = np.unique(near, axis=0, return_counts=True)
        ref = v[c.argmax()]
    full = np.sqrt(((im.astype(np.int32) - ref) ** 2).sum(2)) < tol
    if clip is not None:
        full &= clip
    m = np.zeros(im.shape[:2], bool)
    m[y:y + h, x:x + w] = full[y:y + h, x:x + w]
    # grow into strokes that the loose box cut off (up to 24 px past it)
    lim = np.zeros_like(m); lim[max(0, y - 24):y + h + 24, max(0, x - 24):x + w + 24] = True
    allow = full & lim
    for _ in range(24):
        g = dilate(m, 1) & allow
        if (g == m).all():
            break
        m = g
    return m, tuple(int(t) for t in ref)


def detect_outline(im, core, col):
    """Uniform contrasting ring round the strokes -> its colour, else None."""
    ring = dilate(core, 2) & ~dilate(core, 1)
    px = im[ring].astype(np.int32)
    if len(px) < 20:
        return None
    med = np.median(px, 0)
    close = (np.abs(px - med).sum(1) < 60).mean()
    if close > 0.6 and np.abs(med - np.array(col)).sum() > 150:
        return tuple(int(t) for t in med)
    return None


def fit(lines, area, size, jp_lines, font):
    x, y, w, h = area
    n = max(jp_lines, 1)
    cap = size or max(MIN_SIZE, int(h / n * (1.2 if n == 1 else 1.1)))  # em size of the Japanese glyphs
    s = cap
    while True:
        f = ImageFont.truetype(font, s)
        lh = int(s * 0.95)
        if (max(f.getlength(l) for l in lines) <= w + 2 and lh * len(lines) <= h + s * 0.3) or s <= MIN_SIZE:
            return f, s, lh, cap
        s -= 1


def erase_plan(im, row):
    """Text pixels of one row, found on the original image -> (core, colour, outline, erase mask, problems)."""
    box = tuple(map(int, row['box'].split(',')))
    o = row['opts']
    hint = parse_color(row['color'])
    pm = None
    if 'poly' in o:
        pim = Image.new('1', (im.shape[1], im.shape[0]), 0)
        v = list(map(int, o['poly'].split(',')))
        ImageDraw.Draw(pim).polygon(list(zip(v[0::2], v[1::2])), fill=1)
        pm = np.array(pim)
    core, col = text_pixels(im, box, hint, int(o.get('tol', 60)), pm)
    probs = []
    if core.sum() < 10:
        probs.append('no text pixels in box')
    outline = None
    if o.get('outline', '') == 'none':
        pass
    elif 'outline' in o:
        outline = parse_color(o['outline'])
    else:
        outline = detect_outline(im, core, col)
    pad = int(o.get('pad', 3)) + (2 if outline else 0)
    mask = dilate(core, pad)
    t = bbox(core) or box
    clip = np.zeros_like(mask); clip[max(0, t[1] - 6):t[1] + t[3] + 6, max(0, t[0] - 6):t[0] + t[2] + 6] = True
    mask &= clip
    if pm is not None:
        mask &= pm
    return core, col, outline, mask, probs


def draw_block(out, row, plan):
    """Draw one row's English onto the already erased image -> (new rgb, problems list)."""
    box = tuple(map(int, row['box'].split(',')))
    o = row['opts']
    core, col, outline, _, probs = plan
    probs = list(probs)  # the plan is cached across frames
    en = row['en']
    if en == '-' or not en:
        return out, probs
    lines = en.split('{n}')
    tight = bbox(core) or box
    if 'to' in o:
        area = tuple(map(int, o['to'].split(',')))
    else:  # the text's own lines vertically; the wider of text and box horizontally
        x0, x1 = min(tight[0], box[0]), max(tight[0] + tight[2], box[0] + box[2])
        area = (x0, tight[1], x1 - x0, tight[3])
    font, s, lh, cap = fit(lines, area, int(o.get('size', 0)), len(row['jp'].split('{n}')), FONTS[o.get('font', '')])
    if s <= MIN_SIZE and max(font.getlength(l) for l in lines) > area[2] + 2:
        probs.append(f'English too wide at {MIN_SIZE}px')
    elif s < cap * 0.75:
        probs.append(f'shrunk to {s}px (original ~{cap}px): shorten or give to=')
    x, y, w, h = area
    th = lh * len(lines)
    va = o.get('valign', 'c')
    top = y if va == 't' else y + (h - th) // 2 if va == 'c' else y + h - th
    top -= int(s * 0.12)  # the font's em box sits above its ink
    al = o.get('align', 'c' if 'to' in o else 'l')
    pim = Image.fromarray(out)
    if 'shadow' in o:
        sh = Image.new('L', pim.size, 0)
        sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            lx = place(x, w, font.getlength(l), al)
            sd.text((lx + 1, top + i * lh + 1), l, font=font, fill=255, stroke_width=2, stroke_fill=255)
        sh = sh.filter(ImageFilter.GaussianBlur(1))
        pim = Image.composite(Image.new('RGB', pim.size, (0, 0, 0)), pim, sh.point(lambda v: v * 150 // 255))
    d = ImageDraw.Draw(pim)
    sw = max(1, s // 12) if outline else 0
    for i, l in enumerate(lines):
        lx = place(x, w, font.getlength(l), al)
        d.text((lx, top + i * lh), l, font=font, fill=col, stroke_width=sw, stroke_fill=outline or col)
    return np.array(pim), probs


def place(x, w, lw, al):
    return x if al == 'l' else x + (w - lw) / 2 if al == 'c' else x + w - lw


def nearest(px, pal):
    d = ((px[:, None, :].astype(np.int32) - pal[None, :, :].astype(np.int32)) ** 2).sum(-1)
    return d.argmin(1)


def redraw(b, rows):
    im, pal, bpp = load(b)
    probs = []
    # erase every row first (detected on the original), then draw: a row's erase never wipes another's English
    plans = [erase_plan(im, r) for r in rows]
    if plans:
        im = inpaint(im, np.logical_or.reduce([p[3] for p in plans]))
    for r, plan in zip(rows, plans):
        im, p = draw_block(im, r, plan)
        probs += p
    if pal is not None:
        im = pal[nearest(im.reshape(-1, 3), pal)].reshape(im.shape).astype(np.uint8)
    return im, pal, bpp, probs


def to_tim(b, rgb, pal, bpp):
    """Re-encode rgb into the TIM's own pixel format (palette indices for 4/8 bpp)."""
    _, _, _, pix = tim.parse(b)
    flags = struct.unpack_from('<I', b, 4)[0]
    off = 8 + (struct.unpack_from('<I', b, 8)[0] if flags & 8 else 0) + 12
    H, W = rgb.shape[:2]
    if bpp == 16:
        r, g, bb = (rgb[..., i].astype(np.uint16) >> 3 for i in range(3))
        v = r | g << 5 | bb << 10
        orig = np.frombuffer(pix, '<u2').reshape(H, W)
        v = np.where(orig & 0x8000, v | 0x8000, v)
        v = np.where((v == 0) & (orig != 0), 0x8000, v)  # keep opaque black opaque
        data = v.astype('<u2').tobytes()
    else:
        idx = nearest(rgb.reshape(-1, 3), pal).reshape(H, W).astype(np.uint8)
        data = idx.tobytes() if bpp == 8 else (idx[:, 0::2] | idx[:, 1::2] << 4).astype(np.uint8).tobytes()
    assert len(data) == len(pix)
    return b[:off] + data + b[off + len(data):]


def load_spec(d):
    """-> {image: [row, ...]} in file order."""
    p = os.path.join(ROOT, 'text', 'gfx', d + '.tsv')
    out = {}
    if not os.path.exists(p):
        return out
    for n, line in enumerate(open(p, encoding='utf-8'), 1):
        if not line.strip() or line.startswith('#'):
            continue
        c = line.rstrip('\n').split('\t')
        c += [''] * (6 - len(c))
        if c[1] == 'none':  # checked: no Japanese text in this image
            out.setdefault(c[0], [])
            continue
        opts = {}
        for t in c[5].split():
            k, _, v = t.partition('=')
            opts[k] = v
        out.setdefault(c[0], []).append({'line': n, 'box': c[1], 'color': c[2], 'jp': c[3], 'en': c[4], 'opts': opts})
    return out


def apply(d, image, b):
    """New TIM bytes for one image of directory d (None if it has no English rows)."""
    rows = [r for r in load_spec(d).get(image, []) if r['en']]
    if not rows:
        return None, []
    rgb, pal, bpp, probs = redraw(b, rows)
    return to_tim(b, rgb, pal, bpp), probs


def grid(src, out):
    im = tim.decode(open(src, 'rb').read()).convert('RGB')
    W, H = im.size
    z = 2
    big = im.resize((W * z, H * z), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for x in range(0, W, 20):
        d.line([(x * z, 0), (x * z, H * z)], fill=(0, 255, 255) if x % 100 else (255, 0, 255), width=1)
        d.text((x * z + 2, 2), str(x), fill=(255, 0, 255))
    for y in range(0, H, 20):
        d.line([(0, y * z), (W * z, y * z)], fill=(0, 255, 255) if y % 100 else (255, 0, 255), width=1)
        d.text((2, y * z + 2), str(y), fill=(255, 0, 255))
    big.save(out)


def preview(d, images, out):
    spec = load_spec(d)
    images = images or list(spec)
    tiles, report = [], []
    for image in images:
        b = open(unpacked(d, image), 'rb').read()
        nb, probs = apply(d, image, b)
        a = tim.decode(b).convert('RGB')
        bb = tim.decode(nb).convert('RGB') if nb else a
        t = Image.new('RGB', (a.width * 2 + 4, a.height + 14), (60, 60, 60))
        t.paste(a, (0, 14)); t.paste(bb, (a.width + 4, 14))
        ImageDraw.Draw(t).text((2, 1), image + ('  ! ' + '; '.join(probs) if probs else ''),
                               fill=(255, 80, 80) if probs else (255, 255, 0))
        tiles.append(t)
        report += [f'{image}: {p}' for p in probs]
    cols = 2
    w, h = max(t.width for t in tiles), max(t.height for t in tiles)
    S = Image.new('RGB', (cols * w, ((len(tiles) + cols - 1) // cols) * h), (30, 30, 30))
    for i, t in enumerate(tiles):
        S.paste(t, ((i % cols) * w, (i // cols) * h))
    S.save(out)
    return report


def todo(d):
    """Images of directory d that the spec doesn't mention yet."""
    spec = load_spec(d)
    root = os.path.join(ROOT, 'work', 'unpacked', d)
    out = []
    for p in sorted(os.listdir(root)):
        if not os.path.isdir(os.path.join(root, p)):
            continue
        for f in sorted(os.listdir(os.path.join(root, p))):
            image = f'{p}/{f[:-4]}'
            if image not in spec and open(os.path.join(root, p, f), 'rb').read(4) == b'\x10\0\0\0':
                out.append(image)
    return out


def check(d):
    spec = load_spec(d)
    bad = []
    for image, rows in spec.items():
        p = unpacked(d, image)
        if not os.path.exists(p):
            bad.append(f'{image}: no such image'); continue
        for r in rows:
            try:
                tuple(map(int, r['box'].split(','))); parse_color(r['color'])
            except Exception as e:
                bad.append(f'line {r["line"]}: {e}')
        try:
            _, probs = apply(d, image, open(p, 'rb').read())
            bad += [f'{image}: {x}' for x in probs]
        except Exception as e:
            bad.append(f'{image}: {e!r}')
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'grid':
        grid(a[1], a[2])
    elif a[0] == 'preview':
        out = a[a.index('--out') + 1]
        rest = [x for i, x in enumerate(a[2:]) if x != '--out' and a[2:][i - 1] != '--out' if True]
        rest = [x for x in a[2:] if x not in ('--out', out)]
        for line in preview(a[1], rest, out):
            print(line)
    elif a[0] == 'todo':
        print('\n'.join(todo(a[1])) or 'none')
    elif a[0] == 'check':
        bad = check(a[1]) + [f'{i}: no row and no "none" line' for i in todo(a[1])]
        print('\n'.join(bad) or 'ok')
        sys.exit(1 if bad else 0)
