"""AN2 line-art animations: an2.py sheet FILE.AN2 OUT.png [EVERY] -> contact sheet of the frames.
Format: u16 width, u16 height, u32 n, u32 offsets[n+1]; block 0 = play order (u16 frame numbers), blocks 1..n-1 =
frames, 1 bit per pixel in raster order: 00-BF skip b+1, C0-FF ink b-BF (frame ends early =
rest blank)."""
import struct, sys
from PIL import Image


def load(path):
    d = open(path, 'rb').read()
    w, h, n = struct.unpack_from('<HHI', d, 0)
    offs = struct.unpack_from('<%dI' % (n + 1), d, 8)
    return w, h, [d[offs[i]:offs[i + 1]] for i in range(n)]


def decode(fr, w, h):
    px, p = bytearray(w * h), 0
    for b in fr:
        if b >= 0xC0:
            px[p:p + b - 0xBF] = b'\xff' * (b - 0xBF); p += b - 0xBF
        else:
            p += b + 1
    return Image.frombytes('L', (w, h), bytes(px[:w * h]))


def sheet(path, out, every=1):
    w, h, blocks = load(path)
    frames = list(range(1, len(blocks), every))
    cols = 8
    im = Image.new('L', (cols * w // 2, (len(frames) + cols - 1) // cols * h // 2), 60)
    for k, i in enumerate(frames):
        im.paste(decode(blocks[i], w, h).resize((w // 2, h // 2)), (k % cols * w // 2, k // cols * h // 2))
    im.save(out)


if __name__ == '__main__':
    sheet(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1)
