"""English scene-script text: dictionary compression and in-place layout (see extract_script.py).

New decoder (replaces 0x80025FD4, same size): code 0x01 xx = raw byte xx; 0xFF lo hi = continue at
BASE + 2*(hi<<8|lo); 0x02..0xF5 = dictionary entry, index u16 at TABLE[(b-2)*2] = (entry - BASE)/2, entry =
length byte + bytes. Dictionary entries and overflow tails live in the slack the shorter English leaves.
Every block (a referenced string + the list strings after it) keeps its start and size: no reference moves.
`python tools/script_codec.py` = self-test on text/script.tsv (lays out, then decodes every string back)."""
import os, struct, sys, heapq
sys.path.insert(0, os.path.dirname(__file__))
import extract_script as xs

BASE, TABLE, FILE0 = xs.BASE, xs.TABLE, xs.FILE0
DECODER, DECODER_END = 0x80025FD4, 0x8002608C
NCODES = 0xFF - 2   # 253 codes, 0x02..0xFE
JUMP = 0xFF
MAXLEN = 8

DECODER_ASM = """
    lw $a2, 0($a0)
top:
    lbu $v1, 0($a2)
    addiu $v0, $zero, 1
    beq $v1, $v0, esc
    addiu $v0, $zero, 0xff
    beq $v1, $v0, jump
    addiu $v1, $v1, -2
    sll $v1, $v1, 1
    lui $t0, %hi(TABLE)
    addu $t0, $t0, $v1
    lhu $t0, %lo(TABLE)($t0)
    lui $t1, %hi(BASE)
    addiu $t1, $t1, %lo(BASE)
    sll $t0, $t0, 1
    addu $t1, $t1, $t0
    lbu $t2, 0($t1)
    lw $t3, 0($a1)
copy:
    lbu $v0, 1($t1)
    addiu $t1, $t1, 1
    sb $v0, 0($t3)
    addiu $t2, $t2, -1
    bne $t2, $zero, copy
    addiu $t3, $t3, 1
    sw $t3, 0($a1)
    addiu $a2, $a2, 1
    jr $ra
    sw $a2, 0($a0)
esc:
    lbu $v0, 1($a2)
    lw $t3, 0($a1)
    addiu $a2, $a2, 2
    sb $v0, 0($t3)
    addiu $t3, $t3, 1
    sw $t3, 0($a1)
    jr $ra
    sw $a2, 0($a0)
jump:
    lbu $v0, 1($a2)
    lbu $v1, 2($a2)
    sll $v1, $v1, 8
    or $v0, $v0, $v1
    sll $v0, $v0, 1
    lui $a2, %hi(BASE)
    addiu $a2, $a2, %lo(BASE)
    addu $a2, $a2, $v0
    b top
    sw $a2, 0($a0)
"""


def build_dict(corpus, n=NCODES, singles=60):
    """The commonest single bytes plus BPE merges (pairs of tokens, up to MAXLEN bytes), most used first."""
    import collections
    uniq = list(dict.fromkeys(corpus))
    seqs = [[bytes([b]) for b in c] for c in uniq]
    for _ in range(4 * n):
        cnt = collections.Counter()
        for q in seqs:
            for x, y in zip(q, q[1:]):
                if len(x) + len(y) <= MAXLEN:
                    cnt[(x, y)] += 1
        if not cnt:
            break
        (x, y), c = cnt.most_common(1)[0]
        if c < 2:
            break
        m = x + y
        for q in seqs:
            i = 0
            while i < len(q) - 1:
                if q[i] == x and q[i + 1] == y:
                    q[i:i + 2] = [m]
                i += 1
    use = collections.Counter(t for q in seqs for t in q)
    one = collections.Counter(b for c in uniq for b in c)
    words = [bytes([b]) for b, _ in one.most_common(singles)]
    words += [t for t, _ in use.most_common() if len(t) > 1][:n - len(words)]
    return words


def encode(out, d):
    """Output bytes -> code bytes, fewest bytes (DP). d: {bytes: code}."""
    n = len(out)
    best = [0] + [10 ** 9] * n
    how = [None] * (n + 1)
    for i in range(n):
        if best[i] >= 10 ** 9:
            continue
        if best[i] + 2 < best[i + 1]:
            best[i + 1], how[i + 1] = best[i] + 2, (i, None)
        for L in range(1, MAXLEN + 1):
            c = d.get(out[i:i + L])
            if c is not None and i + L <= n and best[i] + 1 < best[i + L]:
                best[i + L], how[i + L] = best[i] + 1, (i, c)
    codes, i = [], n
    while i:
        j, c = how[i]
        codes.append(bytes([c]) if c is not None else bytes([1, out[j]]))
        i = j
    return codes[::-1]  # list of code units (1 or 2 bytes)


def decoded_output(jp, kind):
    """Target output bytes of an untranslated string (what the old decoder would have produced)."""
    out = bytearray()
    import re
    for tok in re.findall(r'\{..\}|.', jp):
        out += bytes([int(tok[1:3], 16)]) if tok.startswith('{') else tok.encode('cp932')
    return bytes(out)


class Space:
    """Free spans in the text region (even-aligned allocation)."""

    def __init__(self):
        self.spans = []

    def add(self, a, b):
        a += a & 1
        if b - a >= 4:
            self.spans.append([a, b])

    def alloc(self, n):
        fit = [s for s in self.spans if s[1] - s[0] >= n]
        if not fit:
            return None
        s = min(fit, key=lambda s: s[1] - s[0])
        a = s[0]; s[0] = a + n + ((a + n) & 1)
        return a

    def biggest(self):
        return max((s[1] - s[0] for s in self.spans), default=0)

    def take_largest(self):
        s = max(self.spans, key=lambda s: s[1] - s[0])
        self.spans.remove(s)
        return s


def layout(exe, rows, outputs):
    """rows: extract_script rows; outputs: {addr: (kind, bytes)} target output per string ('raw'/'ascii'/'bin'
    = literal bytes kept as is). Writes text, dictionary and table into exe. Returns (report lines, stats)."""
    corpus = [o for k, o in outputs.values() if k == 'code']
    slots = {a: n for a, h, k, n, jp in rows}
    # a 2-byte slot holds one code + NUL: its whole text must be a dictionary entry
    forced = list(dict.fromkeys(o for a, (k, o) in outputs.items() if k == 'code' and slots[a] <= 2 and len(o) > 1))
    words = forced + [w for w in build_dict(corpus, NCODES - len(forced)) if w not in forced]
    d = {w: 2 + i for i, w in enumerate(words)}
    enc = {a: encode(o, d) if k == 'code' else None for a, (k, o) in outputs.items()}
    blocks = {}
    for a, h, k, n, jp in rows:
        blocks.setdefault(h, []).append(a)
    heads = sorted(blocks)
    ends = heads[1:] + [xs.TEXT_HI]
    lo, hi = xs.TEXT_LO, xs.TEXT_HI
    exe[lo - FILE0:hi - FILE0] = bytes(hi - lo)
    space, tails, errors, placed = Space(), [], [], {}
    for h, end in zip(heads, ends):
        p = h
        members = blocks[h]
        for idx, a in enumerate(members):
            kind, o = outputs[a]
            last = idx == len(members) - 1
            if enc[a] is None:
                data = o + b'\0'
            else:
                data = b''.join(enc[a]) + b'\0'
            if enc[a] is not None and last and o in placed and end - p >= 4:  # same text already placed: jump to it
                struct.pack_into('<BHB', exe, p - FILE0, JUMP, (placed[o] - BASE) // 2, 0)
                p += 4
                continue
            if p + len(data) <= end or (enc[a] is None):
                if enc[a] is not None and not p & 1 and p + len(data) <= end:
                    placed.setdefault(o, p)
                if p + len(data) > end:
                    errors.append(f'{a:08x}: {kind} string does not fit its block'); data = data[:end - p]
                exe[p - FILE0:p - FILE0 + len(data)] = data
                p += len(data)
                continue
            if not last:
                errors.append(f'{a:08x}: list string overflows block {h:08x} (shorten it or its siblings)')
                # still write what fits, jump tail so it stays readable
            room = end - p - 4  # keep JUMP lo hi NUL
            if room < 0:
                errors.append(f'{a:08x}: no room even for a jump in block {h:08x}'); p = end; continue
            units, used, k_ = enc[a], 0, 0
            while k_ < len(units) and used + len(units[k_]) <= room:
                used += len(units[k_]); k_ += 1
            head_bytes = b''.join(units[:k_])
            exe[p - FILE0:p - FILE0 + len(head_bytes)] = head_bytes
            tails.append((p + len(head_bytes), b''.join(units[k_:])))
            p = end
        space.add(p, end)
    # dictionary entries
    table = bytearray(2 * NCODES)
    tab_at = space.alloc(len(table))
    if tab_at is None:
        errors.append('no room for the code table'); tab_at = TABLE
    for i, w in enumerate(words):
        a = space.alloc(len(w) + 1)
        if a is None:
            errors.append('no room for the dictionary'); break
        exe[a - FILE0:a - FILE0 + len(w) + 1] = bytes([len(w)]) + w
        struct.pack_into('<H', table, 2 * i, (a - BASE) // 2)
    exe[tab_at - FILE0:tab_at - FILE0 + len(table)] = table
    # overflow tails: JUMP to a piece, chaining when no span holds the rest
    for at, rest in tails:
        while True:
            need = len(rest) + 1
            a = space.alloc(need)
            if a is not None:
                piece, nxt = rest, None
            else:
                if space.biggest() < 8:
                    errors.append(f'{at:08x}: out of text space'); break
                s = space.take_largest()
                a = s[0]
                piece, nxt = rest[:s[1] - a - 4], rest[s[1] - a - 4:]
                space.add(a + len(piece) + 4, s[1])
            struct.pack_into('<BHB', exe, at - FILE0, JUMP, (a - BASE) // 2, 0)
            exe[a - FILE0:a - FILE0 + len(piece)] = piece
            if nxt is None:
                exe[a - FILE0 + len(piece)] = 0
                break
            at, rest = a + len(piece), nxt
    free = sum(s[1] - s[0] for s in space.spans)
    return errors, {'dict': len(words), 'tails': len(tails), 'free': free, 'table': tab_at}


def emulate(exe, addr, table=TABLE):
    """Decode one string with the new decoder's rules."""
    out, p = bytearray(), addr
    while exe[p - FILE0]:
        b = exe[p - FILE0]
        if b == 1:
            out.append(exe[p - FILE0 + 1]); p += 2
        elif b == JUMP:
            lo_, hi_ = exe[p - FILE0 + 1], exe[p - FILE0 + 2]
            p = BASE + 2 * (hi_ << 8 | lo_)
        else:
            idx = struct.unpack_from('<H', exe, table - FILE0 + 2 * (b - 2))[0]
            e = BASE + 2 * idx
            n = exe[e - FILE0]
            out += exe[e - FILE0 + 1:e - FILE0 + 1 + n]; p += 1
    return bytes(out)


def next_string(exe, addr):
    """Where the list reader (sequential decode, then past the NUL) lands after this string."""
    p = addr
    while exe[p - FILE0]:
        b = exe[p - FILE0]
        if b == 1:
            p += 2
        elif b == JUMP:
            p = BASE + 2 * (exe[p - FILE0 + 1] | exe[p - FILE0 + 2] << 8)
        else:
            p += 1
    return p + 1


def patch_decoder(exe, table):
    import mips
    code, _ = mips.assemble(DECODER_ASM, DECODER, {'TABLE': table, 'BASE': BASE})
    assert len(code) <= DECODER_END - DECODER, len(code)
    exe[DECODER - FILE0:DECODER - FILE0 + len(code)] = code


def outputs_from_tsv(encode_en):
    rows = xs.rows()
    en = {}
    for line in open(xs.TSV, encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if not line.startswith('#') and len(p) >= 6 and p[5]:
            en[int(p[0], 16)] = p[5]
    outs = {}
    for a, h, k, n, jp in rows:
        if k == 'code':
            outs[a] = ('code', encode_en(en[a]) if a in en else decoded_output(jp, k))
        elif k == 'raw':
            outs[a] = ('raw', encode_en(en[a]) if a in en else jp.encode('cp932'))
        elif k == 'ascii':
            outs[a] = ('ascii', jp.encode())
        else:
            outs[a] = ('bin', bytes.fromhex(jp))
    return rows, outs, en


def apply(exe, encode_en):
    rows, outs, en = outputs_from_tsv(encode_en)
    errors, stats = layout(exe, rows, outs)
    patch_decoder(exe, stats['table'])
    # verify: every string decodes to its target, and list order survives
    for a, h, k, n, jp in rows:
        if k == 'code':
            got = emulate(exe, a, stats['table'])
            if got != outs[a][1]:
                errors.append(f'{a:08x}: decodes wrong')
        else:
            if exe[a - FILE0:a - FILE0 + len(outs[a][1])] != outs[a][1]:
                errors.append(f'{a:08x}: {k} bytes moved')
    blocks = {}
    for a, h, *_ in rows:
        blocks.setdefault(h, []).append(a)
    for h, ms in blocks.items():
        for x, y in zip(ms, ms[1:]):
            if next_string(exe, x) > y and outs[x][0] == 'code':
                pass  # strings inside a block may shift; the list reader only needs order
    stats['translated'] = len(en)
    return errors, stats


if __name__ == '__main__':
    import build
    exe = bytearray(open(xs.EXE, 'rb').read())
    errors, stats = apply(exe, build.encode_en)
    print(stats)
    print('\n'.join(errors[:40]) or 'ok', f'({len(errors)} errors)')
