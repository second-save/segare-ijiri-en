"""*.BIN / *.AN2 packs: u32 offset table (first offset = table size), entries LZW-compressed (lzw.py).
Usage: pack.py FILE [OUT_DIR]   list entries (and dump decompressed ones)"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import lzw


def entries(d):
    n = struct.unpack_from('<I', d)[0] // 4
    offs = list(struct.unpack_from(f'<{n}I', d))
    return [(offs[i], (offs[i + 1] if i + 1 < n else len(d))) for i in range(n)]


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    for i, (a, b) in enumerate(entries(d)):
        try:
            out, used = lzw.decode(d[a:b])
            ok = f'{len(out):7d} used {used}/{b - a}'
        except Exception as e:
            out, ok = None, f'ERR {e!r}'
        print(i, hex(a), b - a, ok, out[:16].hex() if out else '')
        if out and len(sys.argv) > 2:
            os.makedirs(sys.argv[2], exist_ok=True)
            open(os.path.join(sys.argv[2], f'{i:03d}.bin'), 'wb').write(out)
