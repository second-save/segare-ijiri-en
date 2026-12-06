"""Redraw the Japanese text in the FMVs (STR) and patch them into a disc image with jPSXdec.

Spec text/fmv.tsv, one row per text block (same idea as text/gfx, see tools/gfx.py for colour/opts):
    VIDEO<TAB>first-last<TAB>x,y,w,h<TAB>colour<TAB>japanese<TAB>english<TAB>opts
  VIDEO = DIR/NAME.STR; first-last = frame indexes, inclusive. A video with no text: VIDEO<TAB>none.
  opts  = every gfx.py option, plus
          ref=N  frame where the text is fully visible: its text pixels, colour and English layout are used for
                 the whole range (default the middle frame); on the other frames the English fades with the text
          move   the text moves/zooms: detect it on every frame instead (English follows it)
          hold   the whole picture is still: the ref frame's redraw is pasted on every frame of the range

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
from PIL import Image, ImageDraw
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
        hold = [r for r in rows if 'hold' in r['opts']]
        for r in hold:  # paste the ref frame's redraw over the row's area
            k = r['line']
            if k not in self.held:
                g = frame(self.name, ref_of(r))
                p = self.plan(r)
                e, pr = gfx.draw_block(inpaint_crop(g, p[3]), r, p)
                self.held[k] = (e, (e != g).any(2) | p[3])
                probs += pr
            e, m = self.held[k]
            out[m] = e[m]
        rows = [r for r in rows if 'hold' not in r['opts']]
        plans = [gfx.erase_plan(f, r) if 'move' in r['opts'] else self.plan(r) for r in rows]
        if plans:
            bg = inpaint_crop(out, np.logical_or.reduce([p[3] for p in plans]))
            vis = [1.0 if 'move' in r['opts'] else alpha(f, bg, p[0], p[1]) for r, p in zip(rows, plans)]
            out = bg
            for r, p, a in zip(rows, plans, vis):
                e, pr = gfx.draw_block(out, r, p)
                probs += pr
                out = (out + a * (e.astype(np.float32) - out)).round().astype(np.uint8) if a < 1 else e
        return out, probs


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
