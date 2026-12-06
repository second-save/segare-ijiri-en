"""Redraw the Japanese text in the FMVs (STR) and patch them into a disc image with jPSXdec.

Spec text/fmv.tsv, one row per text block (same idea as text/gfx, see tools/gfx.py for colour/opts):
    VIDEO<TAB>first-last<TAB>x,y,w,h<TAB>colour<TAB>japanese<TAB>english<TAB>opts
  VIDEO = DIR/NAME.STR; first-last = frame indexes, inclusive. A video with no text: VIDEO<TAB>none.
  opts  = every gfx.py option, plus
          ref=N  frame where the text is fully visible: its text pixels, colour and English layout are used for
                 the whole range (default the middle frame); on the other frames the English fades with the text
          move   the text moves/zooms: detect it on every frame instead (English follows it)
          hold   the whole picture is still: the ref frame's redraw is pasted on every frame of the range
          track=A-B  (with hold) on frames A-B the picture is the ref frame split in a left and a right part,
                 each shifted sideways (a wipe): the redraw is pasted with each part's shift, where it matches
          radial=X,Y[,X,Y..]  fill the erased text from the picture at the same distance round X,Y
                 (rings of a tunnel centred there; a far centre = parallel stripes) instead of blurring it in from
                 all sides; several centres: per pixel the one whose two sides agree best
          smear=N  no English: blur the box sideways by N px (unreadable motion blur); bg=M leaves the pixels
                 that equal frame M (the scene the wipe covers) alone

fmv.py frames VIDEO                     decode VIDEO's frames to work/fmv/png (from the original disc)
fmv.py grid VIDEO N OUT.png             frame N at 2x with a 20 px grid
fmv.py preview VIDEO [N..] --out O.png  original | English pairs (default: first/ref/last frame of each row)
fmv.py render [VIDEO..]                 English frames + jPSXdec replace xml under work/fmv/out
fmv.py apply BIN                        index BIN, patch every rendered video into it (in place)
fmv.py check                            every row parses and finds text on its ref frame
fmv.py verify                           decode the patched videos back and compare with the rendered frames
"""
import os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import gfx

ROOT = gfx.ROOT
JAR = os.path.join(ROOT, 'tools', 'jpsxdec', 'jpsxdec_v2.1-beta', 'jpsxdec.jar')
ORIG_IDX = os.path.join(ROOT, 'work', 'fmv', 'orig.idx')
ROM = os.path.join(ROOT, 'rom', 'Segare Ijiri (Japan) (Track 1).bin')
PNG = os.path.join(ROOT, 'work', 'fmv', 'png')
OUT = os.path.join(ROOT, 'work', 'fmv', 'out')
SPEC = os.environ.get('FMV_SPEC') or os.path.join(ROOT, 'text', 'fmv.tsv')


def jpsxdec(*args):
    r = subprocess.run(['java', '-jar', JAR, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'jpsxdec {" ".join(args)}: {r.stdout[-500:]}{r.stderr[-500:]}')
    return r.stdout


def index(idx_path, image=None):
    """-> {VIDEO: item number} from a jPSXdec index (made from image if missing)."""
    if image and not os.path.exists(idx_path):
        jpsxdec('-f', image, '-x', idx_path)
    out = {}
    for line in open(idx_path, encoding='utf-8', errors='replace'):
        m = re.match(r'#:(\d+)\|ID:(.+?\.STR)\[0\]\|.*Type:Video', line)
        if m:
            out[m.group(2)] = int(m.group(1))
    return out


def load_spec():
    out = {}
    for n, line in enumerate(open(SPEC, encoding='utf-8'), 1):
        if not line.strip() or line.startswith('#'):
            continue
        c = line.rstrip('\n').split('\t')
        if len(c) > 1 and c[1] == 'none':
            out.setdefault(c[0], []); continue
        c += [''] * (7 - len(c))
        a, _, b = c[1].partition('-')
        opts = dict((t.partition('=')[0], t.partition('=')[2]) for t in c[6].split())
        out.setdefault(c[0], []).append({'line': n, 'first': int(a), 'last': int(b or a), 'box': c[2],
                                         'color': c[3], 'jp': c[4], 'en': c[5], 'opts': opts})
    return out


def frame_path(video, n):
    p = os.path.join(PNG, f'{video}[0][{n:03d}].png')
    q = os.path.join(PNG, f'{video}[0][{n:02d}].png')  # jPSXdec pads to the frame count's digits
    return q if not os.path.exists(p) and os.path.exists(q) else p


def frames(video):
    if not os.path.exists(frame_path(video, 0)):
        jpsxdec('-x', ORIG_IDX, '-i', str(index(ORIG_IDX)[video]), '-vf', 'png', '-noaud', '-dir', PNG)


def frame(video, n):
    frames(video)
    return np.array(Image.open(frame_path(video, n)).convert('RGB'))


def ref_of(r):
    return int(r['opts'].get('ref', (r['first'] + r['last']) // 2))


def inpaint_crop(im, mask):
    """gfx.inpaint on the mask's bounding box only (whole frames are slow)."""
    b = gfx.bbox(mask)
    if not b:
        return im
    x0, y0 = max(0, b[0] - 8), max(0, b[1] - 8)
    x1, y1 = min(im.shape[1], b[0] + b[2] + 8), min(im.shape[0], b[1] + b[3] + 8)
    out = im.copy()
    out[y0:y1, x0:x1] = gfx.inpaint(im[y0:y1, x0:x1], mask[y0:y1, x0:x1])
    return out


def alpha(f, bg, core, col):
    """How visible the text is on frame f (0..1): its pixels projected from the erased background to the colour."""
    if not core.any():
        return 1.0
    p, b = f[core].astype(np.float32), bg[core].astype(np.float32)
    d = np.array(col, np.float32) - b
    a = ((p - b) * d).sum(1) / np.maximum((d * d).sum(1), 1)
    return float(np.clip(np.median(a), 0, 1))


class Video:
    def __init__(self, name, rows):
        self.name, self.rows, self.plans, self.held = name, rows, {}, {}

    def plan(self, r):
        if r['line'] not in self.plans:
            self.plans[r['line']] = gfx.erase_plan(frame(self.name, ref_of(r)), r)
        return self.plans[r['line']]

    def render(self, n):
        """English frame n (numpy) and its problems, or (None, []) when no row covers n."""
        rows = [r for r in self.rows if r['first'] <= n <= r['last'] and r['en']]
        if not rows:
            return None, []
        f = frame(self.name, n)
        out, probs = f.copy(), []
        for r in rows:
            if 'smear' in r['opts']:
                out = smear(out, f, r, self.name)
        rows = [r for r in rows if 'smear' not in r['opts']]
        hold = [r for r in rows if 'hold' in r['opts']]
        tracked = []
        for r in hold:  # paste the ref frame's redraw over the row's area
            k = r['line']
            if k not in self.held:
                g = frame(self.name, ref_of(r))
                p = self.plan(r)
                bg, rest = radial_rows(g, [r], [p])
                e, pr = gfx.draw_block(inpaint_crop(bg, rest), r, p)
                self.held[k] = (e, (e != g).any(2) | p[3])
                probs += pr
            e, m = self.held[k]
            a, _, b = r['opts'].get('track', '1-0').partition('-')
            if int(a) <= n <= int(b):
                tracked.append(r)
            else:
                out[m] = e[m]
        if tracked:  # all tracked rows at once: one row's widened mask must not paste over another's English
            E, M = frame(self.name, ref_of(tracked[0])).copy(), np.zeros(f.shape[:2], bool)
            for r in tracked:
                e, m = self.held[r['line']]
                E[m], M = e[m], M | m
            out = self.track(out, f, n, tracked[0], E, M)
        rows = [r for r in rows if 'hold' not in r['opts']]
        plans = [gfx.erase_plan(f, r) if 'move' in r['opts'] else self.plan(r) for r in rows]
        if plans:
            bg, rest = radial_rows(out, rows, plans)
            bg = inpaint_crop(bg, rest)
            vis = [1.0 if 'move' in r['opts'] else alpha(f, bg, p[0], p[1]) for r, p in zip(rows, plans)]
            out = bg
            for r, p, a in zip(rows, plans, vis):
                e, pr = gfx.draw_block(out, r, p)
                probs += pr
                out = (out + a * (e.astype(np.float32) - out)).round().astype(np.uint8) if a < 1 else e
        return out, probs

    def track(self, out, f, n, r, e, m):
        """Paste the held redraw (e on mask m, made on the ref frame) shifted like the two wipe halves of frame n."""
        key = (n, ref_of(r))
        if key not in self.held:
            soft = lambda a: np.stack([box3(box3(a[..., i].astype(np.float32))) for i in range(3)], 2)
            g, F = soft(frame(self.name, ref_of(r))), soft(f)  # compared soft: the wipe's echoes still match
            W = F.shape[1]
            def err(dx):
                s, ok = hshift(g, dx)
                return box3(np.where(ok, np.abs(F - s).sum(2), 765))
            R = 140  # widest shift searched (px)
            means = {dx: (lambda x: (x[:, :W // 2].mean(), x[:, W // 2:].mean()))(err(dx)) for dx in range(-R, R + 1)}
            left = min(means, key=lambda d: means[d][0])
            right = min(means, key=lambda d: means[d][1])
            eL, eR = err(left), err(right)
            # per image row, the cut c minimising sum(eL[:c]) + sum(eR[c:]): left part, then right part
            z = np.zeros((eL.shape[0], 1), np.float32)
            cost = np.hstack([z, eL.cumsum(1)]) + np.hstack([eR[:, ::-1].cumsum(1)[:, ::-1], z])
            lab = np.arange(W)[None] < cost.argmin(1)[:, None]
            self.held[key] = (lab, box3(box3(box3(np.where(lab, eL, eR)))), left, right)
        lab, er, left, right = self.held[key]
        o = out.copy()
        wide = np.logical_or.reduce([np.roll(m, k, 1) for k in range(-10, 11)])  # also covers the wipe's echoes
        for dx, part in ((left, lab), (right, ~lab)):
            se, ok = hshift(e, dx)
            sm, _ = hshift(wide, dx)
            use = part & ok & sm & (er < 150)  # 150 = summed RGB error, 7x7 mean: the part is there, not the bolt
            o[use] = se[use]
        return o


def radial_rows(im, rows, plans):
    """Fill the erase masks of rows with radial= by radial_fill -> (image, mask still to inpaint)."""
    rest = np.zeros(im.shape[:2], bool)
    for r, p in zip(rows, plans):
        if 'radial' in r['opts']:
            v = list(map(int, r['opts']['radial'].split(',')))
            im, left = radial_fill(im, p[3], list(zip(v[0::2], v[1::2])))
            rest |= left
        else:
            rest |= p[3]
    return im, rest


def radial_fill(im, mask, centres):
    """Masked pixels from the nearest unmasked ones on their circle round a centre, both ways, blended by
    distance; with several centres, per pixel the one whose two sides agree best (wall rings vs floor stripes)
    -> (image, mask of pixels no circle could fill)."""
    ys, xs = np.nonzero(mask)
    H, W = mask.shape
    best, bad = np.zeros((len(xs), 3), np.float32), np.full(len(xs), np.inf)
    for cx, cy in centres:
        r = np.maximum(np.hypot(xs - cx, ys - cy), 1)
        th = np.arctan2(ys - cy, xs - cx)
        sides = []
        for side in (1, -1):
            col, dist = np.zeros((len(xs), 3), np.float32), np.full(len(xs), np.inf)
            for k in range(1, 700):  # 1 px steps along the arc
                a = th + side * k / r
                x, y = np.round(cx + r * np.cos(a)).astype(int), np.round(cy + r * np.sin(a)).astype(int)
                ok = np.isinf(dist) & (x >= 0) & (x < W) & (y >= 0) & (y < H)
                ok[ok] = ~mask[y[ok], x[ok]]
                col[ok], dist[ok] = im[y[ok], x[ok]], k
                if not np.isinf(dist).any():
                    break
            sides.append((col, dist))
        (c1, d1), (c2, d2) = sides
        w1, w2 = 1 / d1, 1 / d2
        c = (c1 * w1[:, None] + c2 * w2[:, None]) / np.maximum(w1 + w2, 1e-9)[:, None]
        dis = np.where(np.isinf(d1) | np.isinf(d2), 1e6, np.abs(c1 - c2).sum(1))
        dis[np.isinf(d1) & np.isinf(d2)] = np.inf
        take = dis < bad
        best[take], bad[take] = c[take], dis[take]
    out = im.copy()
    have = ~np.isinf(bad)
    out[ys[have], xs[have]] = best[have].round().astype(np.uint8)
    rest = np.zeros_like(mask)
    rest[ys[~have], xs[~have]] = True
    return out, rest


def hshift(a, dx):
    """a moved dx px right (zeros where nothing moved in) and the mask of moved-in pixels."""
    s = np.zeros_like(a)
    ok = np.zeros(a.shape[:2], bool)
    W = a.shape[1]
    if dx >= 0:
        s[:, dx:], ok[:, dx:] = a[:, :W - dx], True
    else:
        s[:, :dx], ok[:, :dx] = a[:, -dx:], True
    return s, ok


def box3(a):
    p = np.pad(a, 1, mode='edge')
    return sum(p[dy:dy + a.shape[0], dx:dx + a.shape[1]] for dy in range(3) for dx in range(3)) / 9


def smear(out, f, r, video):
    """Blur row r's box sideways (feathered edges), except where the frame equals the bg frame."""
    x, y, w, h = map(int, r['box'].split(','))
    k = int(r['opts']['smear'])
    o = out.astype(np.float32)
    p = np.pad(o, ((0, 0), (k, k), (0, 0)), mode='edge')
    c = np.concatenate([np.zeros_like(p[:, :1]), p.cumsum(1)], 1)
    bl = (c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) / (2 * k + 1)
    a = np.zeros(o.shape[:2], np.float32)
    a[y:y + h, x:x + w] = 1
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    if 'bg' in r['opts']:
        same = box3(np.abs(f.astype(np.float32) - frame(video, int(r['opts']['bg']))).sum(2)) < 60
        a *= np.asarray(Image.fromarray((~same * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
                        .filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    return (o + a[..., None] * (bl - o)).round().astype(np.uint8)


def render(videos=None):
    spec = load_spec()
    bad = []
    for name, rows in spec.items():
        if videos and name not in videos or not any(r['en'] for r in rows):
            continue
        v = Video(name, rows)
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
        for n in sorted({n for r in rows if r['en'] for n in range(r['first'], r['last'] + 1)}):
            e, probs = v.render(n)
            bad += [f'{name}#{n}: {p}' for p in probs]
            diff = (e != frame(name, n)).any(2)
            b = gfx.bbox(diff)
            if not b:
                continue
            p = os.path.join(d, f'{n:03d}.png')
            Image.fromarray(e).save(p)
            xml.append(f'<partial-replace frame="{n}" tolerance="2" rect="{b[0]},{b[1]},{b[2]},{b[3]}">{p}</partial-replace>')
        xml.append('</str-replace>')
        open(d + '.xml', 'w').write('\n'.join(xml) + '\n')
        open(d + '.rows', 'w').write(rows_key(rows))
        print(f'{name}: {len(xml) - 3} frames')
    return sorted(set(bad))


def rows_key(rows):
    return repr([{k: v for k, v in r.items() if k != 'line'} for r in rows])


def stale():
    """Videos whose rows changed since they were last rendered."""
    out = []
    for name, rows in load_spec().items():
        p = os.path.join(OUT, name + '.rows')
        if any(r['en'] for r in rows) and (not os.path.exists(p) or open(p).read() != rows_key(rows)):
            out.append(name)
    return out


def apply(image):
    todo = stale()
    if todo:   # first run after this check existed re-renders everything once (~17 min)
        bad = render(todo)
        if bad:
            print('\n'.join(bad))
    idx = os.path.join(OUT, 'target.idx')
    if os.path.exists(idx):
        os.remove(idx)
    items = index(idx, image)
    n = 0
    for name in load_spec():
        x = os.path.join(OUT, name + '.xml')
        if os.path.exists(x) and 'replace frame' in open(x).read():
            jpsxdec('-x', idx, '-i', str(items[name]), '-replaceframes', x)
            zero_tails(image, idx, items[name], [int(f) for f in re.findall(r'frame="(\d+)"', open(x).read())])
            n += 1
    print(f'fmv: {n} videos patched')


def zero_tails(image, idx, item, frames):
    """jPSXdec leaves the old frame's bytes after the new (shorter) bitstream; the original encoder zero-padded.
    Zero every payload byte past 'used bytes' (sector header +0x0C) in the replaced frames, then redo EDC/ECC."""
    import struct, cdsector
    line = next(l for l in open(idx, encoding='utf-8', errors='replace') if l.startswith(f'#:{item}|'))
    a, b = map(int, re.search(r'Sectors:(\d+)-(\d+)', line).group(1, 2))
    want = set(frames)
    with open(image, 'r+b') as f:
        order = []  # header frame numbers in disc order -> frame index
        for lba in range(a, b + 1):
            f.seek(lba * 2352)
            s = bytearray(f.read(2352))
            if s[24:28] != b'\x60\x01\x01\x80':
                continue
            fn = struct.unpack_from('<I', s, 32)[0]
            if fn not in order:
                order.append(fn)
            if order.index(fn) not in want:
                continue
            chunk, used = struct.unpack_from('<H', s, 28)[0], struct.unpack_from('<I', s, 36)[0]
            keep = max(0, min(2016, used - chunk * 2016))
            if any(s[56 + keep:56 + 2016]):
                s[56 + keep:56 + 2016] = bytes(2016 - keep)
                cdsector.finish(s, lba)
                f.seek(lba * 2352); f.write(s)


def verify():
    """Decode every patched video back from the last apply() target and compare it with the rendered frames."""
    import shutil, tempfile
    idx = os.path.join(OUT, 'target.idx')
    items = index(idx)
    worst, bad = 0.0, []
    for name in load_spec():
        x = os.path.join(OUT, name + '.xml')
        if not os.path.exists(x):
            continue
        frames = dict((int(n), p) for n, p in re.findall(r'frame="(\d+)"[^>]*>([^<]+)<', open(x).read()))
        if not frames:
            continue
        tmp = tempfile.mkdtemp()
        try:
            jpsxdec('-x', idx, '-i', str(items[name]), '-vf', 'png', '-noaud', '-start', str(min(frames)),
                    '-end', str(max(frames)), '-dir', tmp)
            got = {int(re.search(r'\[(\d+)\]\.png$', f).group(1)): os.path.join(d, f)
                   for d, _, fs in os.walk(tmp) for f in fs}
            for n, p in frames.items():
                a = np.asarray(Image.open(p).convert('RGB'), np.float32)
                b = np.asarray(Image.open(got[n]).convert('RGB'), np.float32)
                e = float(np.abs(a - b).mean())
                worst = max(worst, e)
                if e > 6:
                    bad.append(f'{name}#{n}: mean error {e:.1f}')
        finally:
            shutil.rmtree(tmp)
    print(f'worst mean error {worst:.2f}')
    return bad


def preview(video, ns, out):
    rows = load_spec()[video]
    if not ns:
        ns = sorted({n for r in rows if r['en'] for n in (r['first'], ref_of(r), r['last'])})
    v = Video(video, rows)
    tiles = []
    for n in ns:
        f = frame(video, n)
        e, probs = v.render(n)
        t = Image.new('RGB', (644, 254), (60, 60, 60))
        t.paste(Image.fromarray(f), (0, 14)); t.paste(Image.fromarray(e if e is not None else f), (324, 14))
        ImageDraw.Draw(t).text((2, 1), f'{video}#{n}' + ('  ! ' + '; '.join(probs) if probs else ''),
                               fill=(255, 80, 80) if probs else (255, 255, 0))
        tiles.append(t)
    S = Image.new('RGB', (644, 254 * len(tiles)))
    for i, t in enumerate(tiles):
        S.paste(t, (0, 254 * i))
    S.save(out)


def grid(video, n, out):
    big = Image.fromarray(frame(video, n)).resize((640, 480), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for x in range(0, 320, 20):
        d.line([(x * 2, 0), (x * 2, 480)], fill=(0, 255, 255) if x % 100 else (255, 0, 255))
        d.text((x * 2 + 2, 2), str(x), fill=(255, 0, 255))
    for y in range(0, 240, 20):
        d.line([(0, y * 2), (640, y * 2)], fill=(0, 255, 255) if y % 100 else (255, 0, 255))
        d.text((2, y * 2 + 2), str(y), fill=(255, 0, 255))
    big.save(out)


def check():
    bad = []
    for name, rows in load_spec().items():
        v = Video(name, rows)
        for r in rows:
            try:
                if v.plan(r)[0].sum() < 10:
                    bad.append(f'line {r["line"]} {name}: no text pixels on ref frame {ref_of(r)}')
            except Exception as e:
                bad.append(f'line {r["line"]} {name}: {e!r}')
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'frames':
        frames(a[1])
    elif a[0] == 'grid':
        grid(a[1], int(a[2]), a[3])
    elif a[0] == 'preview':
        out = a[a.index('--out') + 1]
        preview(a[1], [int(x) for x in a[2:] if x not in ('--out', out)], out)
    elif a[0] == 'render':
        print('\n'.join(render(a[1:])) or 'ok')
    elif a[0] == 'apply':
        apply(a[1])
    elif a[0] == 'verify':
        bad = verify()
        print('\n'.join(bad) or 'ok')
        sys.exit(1 if bad else 0)
    elif a[0] == 'check':
        bad = check()
        print('\n'.join(bad) or 'ok')
        sys.exit(1 if bad else 0)
