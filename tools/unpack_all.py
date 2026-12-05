"""Decompress every pack entry on the extracted disc: work/unpacked/<DIR>/<FILE>/<NNN>.bin, plus a summary
of each entry's kind (TIM bpp/size, or the first bytes). Usage: unpack_all.py DISC_DIR OUT_DIR"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import lzw, pack


def kind(b):
    if len(b) >= 8 and b[:4] == b'\x10\0\0\0':
        flags = struct.unpack_from('<I', b, 4)[0]
        o = 8
        if flags & 8:
            o += struct.unpack_from('<I', b, o)[0]
        _, x, y, w, h = struct.unpack_from('<IHHHH', b, o)
        bpp = (4, 8, 16, 24)[flags & 3]
        return f'TIM{bpp} {w * 16 // bpp}x{h}'
    return 'raw ' + b[:8].hex()


def main(src, dst):
    for root, _, files in os.walk(src):
        for f in sorted(files):
            if f.split('.')[-1] in ('STR', 'XA', 'VB', 'DA') or f.startswith('SLPM'):
                continue
            p = os.path.join(root, f)
            d = open(p, 'rb').read()
            rel = os.path.relpath(p, src)
            try:
                ents = pack.entries(d)
                assert 0 < len(ents) < 2000 and ents[0][0] == 4 * len(ents)
                assert all(a <= b <= len(d) for a, b in ents)
            except Exception:
                ents = None
            if not ents:
                try:
                    out, _ = lzw.decode(d)
                    assert 0 < len(out) < 4 << 20
                    ents = [(0, len(d))]; whole = True
                except Exception:
                    print(rel, 'raw'); continue
            for i, (a, b) in enumerate(ents):
                try:
                    out, _ = lzw.decode(d[a:b])
                    assert len(out) < 4 << 20
                except Exception:
                    print(rel, i, 'not lzw'); continue
                o = os.path.join(dst, rel, f'{i:03d}.bin')
                os.makedirs(os.path.dirname(o), exist_ok=True)
                open(o, 'wb').write(out)
                print(rel, i, len(out), kind(out))


if __name__ == '__main__':
    main(*sys.argv[1:3])
