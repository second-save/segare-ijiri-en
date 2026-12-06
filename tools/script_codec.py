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
NCODES = 0xF6 - 2   # 244 codes, 0x02..0xF5: the index fills the old table at TABLE exactly (0xF6..0xFD unused)
JUMP = 0xFF        # lo hi: continue at BASE + 2*(hi<<8|lo)
LJUMP = 0xFE       # lo hi: continue at LOW + 2*(hi<<8|lo)
MAXLEN = 8

DECODER_ASM = """
    lw $a2, 0($a0)
    nop                           # load delay slot: a2 is not loaded yet
top:
    lbu $v1, 0($a2)
    addiu $v0, $zero, 1
    beq $v1, $v0, esc
    addiu $v0, $zero, 0xff
    beq $v1, $v0, jump
    addiu $v0, $zero, 0xfe
    beq $v1, $v0, jumplow
    lui $t1, 0x8001
    sll $v1, $v1, 1
    lui $t0, %hi(TABLEM4)
    addu $t0, $t0, $v1
    lhu $t0, %lo(TABLEM4)($t0)
    lui $t3, %hi(BASE)            # load delay slot: t0 is not loaded yet
    andi $v0, $t0, 0x8000
    beq $v0, $zero, low
    sll $t0, $t0, 1
    addiu $t1, $t3, %lo(BASE)
low:
    addu $t1, $t1, $t0
    lbu $t2, 0($t1)
entry:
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
    move $t1, $a2
    addiu $t2, $zero, 1
    b entry
    addiu $a2, $a2, 1
jump:
    lui $t1, %hi(BASE)
    addiu $t1, $t1, %lo(BASE)
jumplow:
    lbu $v0, 1($a2)
    lbu $v1, 2($a2)
    sll $v0, $v0, 1
    sll $v1, $v1, 9
    or $v0, $v0, $v1
    addu $t2, $t1, $v0
    j EXTJMP
    nop
"""

# A jump that lands on a NUL ends the string there (the decoder stores that NUL as its position and returns):
# overflow tails of the stage menu lists end with a jump back to their slot's NUL, so the list reader goes on
# to the next string. No global state: the game decodes several strings at once (text + prompts).
# EXTJMP lives in dead code the glyph hooks left in a renderer (build.RENDERERS).
MENU_END = 0x800C818E   # stage menu records (title, "Txx xx", word lists) end where the raw word list starts
EXTJMP, EXTJMP_END = 0x8002C5E0, 0x8002C60C
EXTJMP_ASM = """
    move $a2, $t2
    lbu $v0, 0($a2)
    nop
    bne $v0, $zero, TOP
    sw $a2, 0($a0)
    jr $ra
    nop
"""

LOW = 0x80010000   # index entries below 0x8000 point at LOW + 2*v (EXE slot slack), others at BASE + 2*v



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


def list_continuations(rows):
    """Block heads a stage-menu word list reads on into: inside a menu record (from the block holding its
    "Txx xx" id up to the next such block), every later block head. Their preceding padding must stay NUL."""
    heads = sorted({h for a, h, *_ in rows})
    rec = {h for a, h, k, n, jp in rows if k == 'ascii'}
    out, inside = set(), False
    for h in heads:
        if h >= MENU_END:
            break
        if h in rec:
            inside = True
        elif inside:
            out.add(h)
    return out


def jump_bytes(a):
    op, rel = (JUMP, a - BASE) if a >= BASE else (LJUMP, a - LOW)
    assert not rel & 1 and 0 <= rel < 0x20000, hex(a)
    return struct.pack('<BH', op, rel // 2)


def put_jump(exe, at, a):
    exe[at - FILE0:at - FILE0 + 4] = jump_bytes(a) + b'\0'


def layout(exe, rows, outputs, low=()):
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
    continues = list_continuations(rows)
    lo, hi = xs.TEXT_LO, xs.TEXT_HI
    exe[lo - FILE0:hi - FILE0] = bytes(hi - lo)
    space, tails, errors, placed = Space(), [], [], {}
    for h, end in zip(heads, ends):
        members, force = blocks[h], set()
        while True:   # redone with an earlier member forced into a tail when a jump-back would need an odd NUL
            p, btails, bplaced, berrors, redo = h, [], {}, [], False
            for idx, a in enumerate(members):
                kind, o = outputs[a]
                last = idx == len(members) - 1
                data = o + b'\0' if enc[a] is None else b''.join(enc[a]) + b'\0'
                # same text already placed: jump to it (outside the menu lists, which read on past each NUL)
                if enc[a] is not None and o in placed and len(data) > 4 and end - p >= 4 and h >= MENU_END:
                    put_jump(exe, p, placed[o])
                    p += 4
                    continue
                if kind == 'raw':   # word-list names are read in place by index (0x80025FC0, no decoding)
                    if p > a or len(data) > slots[a]:
                        berrors.append(f'{a:08x}: raw name does not fit its own slot ({len(data)} > {slots[a]})')
                    exe[max(p, a) - FILE0:a + slots[a] - FILE0] = bytes(a + slots[a] - max(p, a))
                    p = max(p, a)
                    data = data[:slots[a]]
                    if a + len(data) + 4 <= a + slots[a]:   # the rest of the slot: free space (names are read by index)
                        space.add(a + len(data), a + slots[a])
                    exe[p - FILE0:p - FILE0 + len(data)] = data
                    p = a + slots[a]
                    continue
                if a not in force and (p + len(data) <= end or enc[a] is None):
                    if enc[a] is not None and not p & 1 and p + len(data) <= end:
                        bplaced.setdefault(o, p)
                    if p + len(data) > end:
                        berrors.append(f'{a:08x}: {kind} string does not fit its block'); data = data[:end - p]
                    exe[p - FILE0:p - FILE0 + len(data)] = data
                    p += len(data)
                    continue
                if not last and a not in force:
                    berrors.append(f'{a:08x}: list string overflows block {h:08x} (shorten it or its siblings)')
                room = end - p - 4  # keep JUMP lo hi NUL
                if room < 0:
                    prev = [m for m in members[:idx] if enc[m] is not None and m not in force]
                    if h < MENU_END and prev:
                        force.add(prev[-1]); redo = True; break
                    berrors.append(f'{a:08x}: no room even for a jump in block {h:08x}'); p = end; break
                units, used, k_ = enc[a], 0, 0
                while a not in force and k_ < len(units) and used + len(units[k_]) <= room:
                    used += len(units[k_]); k_ += 1
                back = None
                if h < MENU_END:   # jump back to an even NUL right after this slot's jump: at+3 (or at+4 if last)
                    while k_ and (p + used + 3) & 1 and (not last or p + used + 4 >= end):
                        k_ -= 1; used -= len(units[k_])
                    back = p + used + 3 + ((p + used + 3) & 1)
                    if back & 1 or (back > p + used + 3 and (not last or back >= end)):
                        prev = [m for m in members[:idx] if enc[m] is not None and m not in force]
                        if prev:
                            force.add(prev[-1]); redo = True; break
                        berrors.append(f'{a:08x}: no even NUL for the jump back in block {h:08x}')
                head_bytes = b''.join(units[:k_])
                exe[p - FILE0:p - FILE0 + len(head_bytes)] = head_bytes
                btails.append((p + len(head_bytes), units[k_:] + ([jump_bytes(back)] if back else [])))
                p = p + used + 4 if not last else end
            if not redo:
                break
        tails += btails; errors += berrors
        for o, at in bplaced.items():
            placed.setdefault(o, at)
        if end not in continues:   # a stage-menu word list reads on into the next block: padding stays NUL
            space.add(p, end)
    lowspace = Space()
    for g in low:
        lowspace.add(*g)

    def alloc(n):  # text holes first (best fit), then the EXE slot gaps
        return space.alloc(n) or lowspace.alloc(n)
    # dictionary entries: short, so they fill the small holes the shorter English leaves
    table = bytearray(2 * NCODES)
    tab_at = TABLE
    for i, w in sorted(enumerate(words), key=lambda iw: -len(iw[1])):
        a = alloc(len(w) + 1)
        if a is None:
            errors.append('no room for the dictionary'); break
        v = (a - BASE) // 2 if a >= BASE else (a - LOW) // 2
        assert (v >= 0x8000) == (a >= BASE + 0x10000) and v < 0x10000, hex(a)
        exe[a - FILE0:a - FILE0 + len(w) + 1] = bytes([len(w)]) + w
        struct.pack_into('<H', table, 2 * i, v)
    exe[tab_at - FILE0:tab_at - FILE0 + len(table)] = table
    # overflow tails, longest first: JUMP to a piece; when no hole holds the rest, fill the largest hole and chain
    for at, units in sorted(tails, key=lambda t: -sum(map(len, t[1]))):
        while True:
            rest = b''.join(units)
            end_ = b'' if units[-1][:1] in (bytes([JUMP]), bytes([LJUMP])) and len(units[-1]) == 3 else b'\0'
            a = alloc(len(rest) + len(end_))
            if a is not None:
                put_jump(exe, at, a)
                exe[a - FILE0:a - FILE0 + len(rest) + len(end_)] = rest + end_
                break
            big = max([space, lowspace], key=lambda sp: sp.biggest())
            if big.biggest() < 6:
                errors.append(f'{at:08x}: out of text space ({len(rest) + 1} bytes short)'); break
            s_ = big.take_largest()
            a, room = s_[0], s_[1] - s_[0] - 4     # piece, then JUMP lo hi NUL
            k_, used = 0, 0
            while used + len(units[k_]) <= room:
                used += len(units[k_]); k_ += 1
            put_jump(exe, at, a)
            exe[a - FILE0:a - FILE0 + used] = b''.join(units[:k_])
            at, units = a + used, units[k_:]
    free = sum(s[1] - s[0] for s in space.spans)
    return errors, {'dict': len(words), 'tails': len(tails), 'free': free, 'table': tab_at,
                    'low_free': sum(s_[1] - s_[0] for s_ in lowspace.spans)}


def emulate(exe, addr, table=TABLE):
    """Decode one string with the new decoder's rules."""
    out, p = bytearray(), addr
    while exe[p - FILE0]:
        b = exe[p - FILE0]
        if b == 1:
            out.append(exe[p - FILE0 + 1]); p += 2
        elif b in (JUMP, LJUMP):
            lo_, hi_ = exe[p - FILE0 + 1], exe[p - FILE0 + 2]
            p = (BASE if b == JUMP else LOW) + 2 * (hi_ << 8 | lo_)
        else:
            idx = struct.unpack_from('<H', exe, table - FILE0 + 2 * (b - 2))[0]
            e = (BASE if idx & 0x8000 else LOW) + 2 * idx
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
        elif b in (JUMP, LJUMP):
            p = (BASE if b == JUMP else LOW) + 2 * (exe[p - FILE0 + 1] | exe[p - FILE0 + 2] << 8)
        else:
            p += 1
    return p + 1


def patch_decoder(exe, table):
    import mips
    syms = {'TABLEM4': table - 4, 'BASE': BASE, 'EXTJMP': EXTJMP}
    code, s = mips.assemble(DECODER_ASM, DECODER, syms)
    assert len(code) <= DECODER_END - DECODER, len(code)
    exe[DECODER - FILE0:DECODER - FILE0 + len(code)] = code
    syms['TOP'] = s['top']
    c, _ = mips.assemble(EXTJMP_ASM, EXTJMP, syms)
    assert EXTJMP + len(c) <= EXTJMP_END
    exe[EXTJMP - FILE0:EXTJMP - FILE0 + len(c)] = c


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


def apply(exe, encode_en, low=()):
    rows, outs, en = outputs_from_tsv(encode_en)
    before = bytes(exe)
    errors, stats = layout(exe, rows, outs, low)
    patch_decoder(exe, stats['table'])
    import numpy as np
    allowed = [(xs.TEXT_LO, xs.TEXT_HI), (TABLE, TABLE + 2 * NCODES), (DECODER, DECODER_END), (EXTJMP, EXTJMP_END)] + \
        [tuple(g) for g in low]
    for i in np.flatnonzero(np.frombuffer(before, np.uint8) != np.frombuffer(bytes(exe), np.uint8)):
        a = int(i) + FILE0
        if not any(x <= a < y for x, y in allowed):
            errors.append(f'{a:08x}: script layout wrote outside its ranges'); break
    # verify: walk each block as the list reader does (members follow each other); every string decodes to its target
    blocks = {}
    for a, h, *_ in rows:
        blocks.setdefault(h, []).append(a)
    heads, continues = sorted(blocks), list_continuations(rows)
    for h, ms in blocks.items():
        p = h
        for a in ms:
            k, want = outs[a]
            if k == 'code':
                if emulate(exe, p, stats['table']) != want:
                    errors.append(f'{a:08x}: decodes wrong')
                p = next_string(exe, p)
            else:
                if k == 'raw':   # pinned at its own address (read by index); the slot's rest may hold other text
                    if p > a:
                        errors.append(f'{a:08x}: raw name not at its address')
                    p = a
                if exe[p - FILE0:p - FILE0 + len(want) + 1] != want + b'\0':
                    errors.append(f'{a:08x}: {k} bytes moved')
                p += len(want) + 1
        # lists run on into the next block: past this block's last string and its NUL padding comes the next head
        nxt = ([x for x in heads if x > h] or [xs.TEXT_HI])[0]
        while p < nxt and not exe[p - FILE0]:
            p += 1
        if p != nxt and nxt in continues:
            errors.append(f'{ms[-1]:08x}: reading on lands at {p:08x}, not the next string {nxt:08x}')
    stats['translated'] = len(en)
    return errors, stats


if __name__ == '__main__':
    import build
    exe = bytearray(open(xs.EXE, 'rb').read())
    pool = build.patch_code(exe)   # same free EXE space as the build: slot gaps left by the EXE strings
    build.patch_strings(exe, build.load_strings(os.path.join(build.ROOT, 'text', 'exe.tsv')), pool)
    errors, stats = apply(exe, build.encode_en, [g for g in pool[3] if g[1] <= 0x80020000] + [[pool[0], pool[1]]])  # as build.py
    print(stats)
    print('\n'.join(errors[:40]) or 'ok', f'({len(errors)} errors)')
