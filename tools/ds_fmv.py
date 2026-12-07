"""Play any video in headless DuckStation: a scratch copy of the built disc gets the EXE's OPEN1 record (video table
0x800E155C, 12-byte records: path ptr, u16 1, u16 frame count, u32 0) replaced by the chosen video's record, so the
new-game route (work/qa/ng_house.txt) plays that video where the opening video plays.
  .venv/bin/python tools/ds_fmv.py OUT T18/T1801.STR [MYHOME2/HS9C.STR ..] [--every 10] [--jobs 4]
  .venv/bin/python tools/ds_fmv.py OUT --all [--jobs 4]      every patched video (work/fmv/out/*/*.xml with replaced frames)
Shots: OUT/<DIR_NAME>/fNNNNNN.png. Prints per video: shots, then the 3 worst replaced frames as\nerror@frame:best shot (see check()). Kept: every 20th shot and those best shots. Disc copies: work/fmvwarp (APFS clones, only the EXE sectors differ)."""
import argparse, glob, os, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import cdsector
from disc import Disc, RAW

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(R, 'build')
SRC = os.path.join(BUILD, 'Segare Ijiri (English) (Track 1).bin')
TABLE, OPEN1 = 0x800E155C, 229
START = 2050   # route frame where OPEN1's first picture shows (work/qa/ds3)
FPS_FRAMES = 4  # 60 Hz frames per video frame at 15 fps
KEEP = 1500    # shots before this are the route, deleted


def table(exe):
    """name -> record index, frame count; the table ends at the first record whose path pointer is not a string."""
    out, i = {}, 0
    while True:
        o = TABLE - 0x80010000 + 0x800 + 12 * i
        p, one, n = struct.unpack_from('<IHH', exe, o)
        if not 0x80012000 <= p < 0x80014000:
            return out
        s = exe[p - 0x80010000 + 0x800:].split(b'\0')[0].decode().lstrip('\\').replace('\\', '/').split(';')[0]
        out[s] = (i, n)
        i += 1


def make_disc(work, name, rec):
    """Clone the build and patch the EXE sector holding record OPEN1 with `rec` (12 bytes)."""
    d = os.path.join(work, name.replace('/', '_'))
    os.makedirs(d, exist_ok=True)
    bin_ = os.path.join(d, 'track1.bin')
    if os.path.exists(bin_):
        os.remove(bin_)
    subprocess.run(['cp', '-c', SRC, bin_], check=True)
    disc = Disc(bin_)
    lba0 = disc.files['SLPM_862.30'][0]
    disc.f.close()
    off = TABLE - 0x80010000 + 0x800 + 12 * OPEN1
    with open(bin_, 'r+b') as f:
        for k in range(12):  # byte by byte: the record may straddle two sectors
            lba, pos = lba0 + (off + k) // 2048, (off + k) % 2048
            f.seek(lba * RAW); s = bytearray(f.read(RAW))
            s[24 + pos] = rec[k]
            f.seek(lba * RAW); f.write(cdsector.finish(s, lba))
    cue = os.path.join(d, 'disc.cue')
    open(cue, 'w').write(open(os.path.join(BUILD, 'Segare Ijiri (English).cue')).read()
                         .replace('Segare Ijiri (English) (Track 1).bin', 'track1.bin')
                         .replace('"Track 2.bin"', '"' + os.path.join(BUILD, 'Track 2.bin') + '"')
                         .replace('"Track 3.bin"', '"' + os.path.join(BUILD, 'Track 3.bin') + '"'))
    return cue


def check(out, name):
    """Each replaced frame (work/fmv/out/<video>/NNN.png, the picture fmv.py encoded) against its best-matching
    shot, after finding where the 320x240 frame sits in the 319x224 shot. A clean decode matches within ~5 (mean
    abs RGB error); a glitched or missing frame doesn't. -> [(error, frame, shot)], worst first."""
    import numpy as np
    from PIL import Image
    x = open(os.path.join(R, 'work', 'fmv', 'out', name + '.xml')).read()
    refs = {int(k): p for k, p in re.findall(r'frame="(\d+)"[^>]*>([^<]+)<', x)}
    shots = sorted(glob.glob(os.path.join(out, 'f*.png')))
    size = Image.open(shots[-1]).size  # the boot screens run in another display mode
    shots = [f for f in shots if Image.open(f).size == size]
    S = np.stack([np.asarray(Image.open(f).convert('RGB'), np.int16) for f in shots])
    h, w = S.shape[1:3]
    ref = lambda k: np.asarray(Image.open(refs[k]).convert('RGB'), np.int16)
    mid = ref(sorted(refs)[len(refs) // 2])
    offs = [(dx, dy) for dy in range(mid.shape[0] - h + 1) for dx in range(mid.shape[1] - w + 1)]
    dx, dy = min(offs, key=lambda o: np.abs(S[:, ::4] - mid[o[1]:o[1] + h:4, o[0]:o[0] + w]).mean((1, 2, 3)).min())
    res = []
    for k in refs:
        e = np.abs(S - ref(k)[dy:dy + h, dx:dx + w]).mean((1, 2, 3))
        res.append((float(e.min()), k, os.path.basename(shots[int(e.argmin())])))
    return sorted(res, reverse=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('out')
    a.add_argument('videos', nargs='*')
    a.add_argument('--all', action='store_true')
    a.add_argument('--every', type=int, default=2)
    a.add_argument('--jobs', type=int, default=4)
    o = a.parse_args()
    exe = Disc(SRC).read_file('SLPM_862.30')
    tab = table(exe)
    assert list(tab)[OPEN1] == 'OPED/OPEN1.STR', 'video table moved'
    names = o.videos
    if o.all:
        out_ = os.path.join(R, 'work', 'fmv', 'out')  # the videos fmv.apply patches: a render with replaced frames
        names = sorted(os.path.relpath(x, out_)[:-4] for x in glob.glob(os.path.join(out_, '*', '*.xml'))
                       if 'replace frame' in open(x).read())
    work = os.path.join(R, 'work', 'fmvwarp')

    def one(name):
        i, n = tab[name]
        o_ = TABLE - 0x80010000 + 0x800 + 12 * i
        cue = make_disc(work, name, exe[o_:o_ + 12])
        frames = START + n * FPS_FRAMES + 240
        out = os.path.join(o.out, name.replace('/', '_').replace('.STR', ''))
        r = subprocess.run([sys.executable, os.path.join(R, 'tools', 'ds_run.py'), out, '--route',
                            os.path.join(R, 'work', 'qa', 'ng_house.txt'), '--frames', str(frames), '--every',
                            str(o.every), '--cue', cue], capture_output=True, text=True)
        os.remove(cue.replace('disc.cue', 'track1.bin'))
        for f in glob.glob(os.path.join(out, 'f*.png')):  # the route before the video
            if int(os.path.basename(f)[1:7]) < KEEP:
                os.remove(f)
        worst = check(out, name)
        keep = {w[2] for w in worst[:3]}
        for f in glob.glob(os.path.join(out, 'f*.png')):  # disk: keep every 20th frame + the worst matches
            b = os.path.basename(f)
            if int(b[1:7]) % 20 and b not in keep:
                os.remove(f)
        shutil.rmtree(os.path.join(out, 'raw'), ignore_errors=True)
        return f'{name}\t{n}\t{r.stdout.split()[3]}\t' + '\t'.join(f'{e:.1f}@{k}:{s}' for e, k, s in worst[:3])

    with ThreadPoolExecutor(o.jobs) as ex:
        for line in ex.map(one, names):
            print(line, flush=True)


if __name__ == '__main__':
    main()
