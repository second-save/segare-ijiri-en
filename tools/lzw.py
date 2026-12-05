"""The game's LZW variant (EXE 0x800316BC): u32 output size, then MSB-first codes starting at 9 bits.
Code < 0x100 = literal; else entry code-0x100 = (output position, length). Each token adds an entry
(position before the token, token length + 1); 0xF00 entries reset the table (no entry added that step)."""
import struct


def decode(src, maxout=None):
    size = struct.unpack_from('<I', src)[0]
    if maxout is not None:
        size = min(size, maxout)
    pos, bits, nbits = 4, 0, 0
    w, limit, count = 9, 0x200, 0
    ent_pos, ent_len = [0] * 0xF00, [0] * 0xF00
    out = bytearray()
    remaining = size
    while remaining > 0:
        while nbits < w:
            bits = (bits << 8) | src[pos]; pos += 1; nbits += 8
        nbits -= w
        c = (bits >> nbits) & ((1 << w) - 1)
        bits &= (1 << nbits) - 1
        if c < 0x100:
            ln, start, n = 2, len(out), 1
        else:
            i = c - 0x100
            ln, start, n = ent_len[i] + 1, len(out), ent_len[i]
            src_pos = ent_pos[i]
        # add entry (before writing), same order as the game
        if count >= 0xF00:
            w, count, limit = 9, 0, 0x200
        else:
            ent_pos[count], ent_len[count] = start, ln
            count += 1
            if count - 1 + 0x101 == limit:
                limit *= 2; w += 1
        remaining -= ln - 1
        if c < 0x100:
            out.append(c)
        else:
            for k in range(n):
                out.append(out[src_pos + k])
    return bytes(out), pos


def encode(data):
    """Greedy encoder producing a stream decode() reads back exactly."""
    w, limit, count = 9, 0x200, 0
    entries = {}            # bytes -> entry index (only complete entries)
    ent = [None] * 0xF00    # index -> (pos, len)
    lens = set()
    out, acc, nacc = bytearray(struct.pack('<I', len(data))), 0, 0
    p, n = 0, len(data)
    while p < n:
        best, bl = None, 1
        for L in sorted(lens, reverse=True):
            if L <= bl or p + L > n:
                continue
            i = entries.get(data[p:p + L])
            if i is not None:
                best, bl = i, L
                break
        code = data[p] if best is None else best + 0x100
        acc = (acc << w) | code; nacc += w
        while nacc >= 8:
            nacc -= 8; out.append((acc >> nacc) & 0xFF)
        acc &= (1 << nacc) - 1
        # mirror the decoder's table update
        if count >= 0xF00:
            w, count, limit = 9, 0, 0x200
            entries.clear(); lens.clear()
        else:
            ent[count] = (p, bl + 1)
            if p + bl + 1 <= n:
                key = data[p:p + bl + 1]
                entries.setdefault(key, count)
                lens.add(bl + 1)
            count += 1
            if count - 1 + 0x101 == limit:
                limit *= 2; w += 1
        p += bl
    if nacc:
        out.append((acc << (8 - nacc)) & 0xFF)
    return bytes(out)


if __name__ == '__main__':
    import os, sys
    for f in sys.argv[1:]:
        d = open(f, 'rb').read()
        out, used = decode(d)
        print(f, len(d), '->', len(out), 'used', used)
        assert decode(encode(out))[0] == out
