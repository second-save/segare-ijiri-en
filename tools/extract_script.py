"""Scene-script text (the game's dialogue) -> text/script.tsv.

The script block starts at BASE (0x800B5E08); its bytecode refers to strings by u16 half-word offsets from BASE.
Text lives in TEXT_LO..TEXT_HI. Two kinds of string:
  code: one byte per character through the table at 0x80083790 (code b -> Shift-JIS table[b-2]),
        byte 0x01 = next byte raw (0x01 0x01 = line break {01}).
  raw:  plain Shift-JIS (the name/word lists read with strcpy).
A block = a string referenced from the bytecode plus the unreferenced strings that follow it (scene lists read
sequentially). The build keeps every block's start and size, so no reference ever moves.
Columns: addr, block (addr of its head), kind, slot bytes (to next string, incl. NUL), japanese, english.
"""
import os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, 'work', 'disc', 'SLPM_862.30')
TSV = os.path.join(ROOT, 'text', 'script.tsv')
FILE0 = 0x8000F800
BASE = 0x800B5E08
TABLE = 0x80083790
TEXT_LO, TEXT_HI = 0x800C7330, 0x800CE678   # binary tables follow (anim data: rewriting them crashes the game)


def table(d):
    return {b: d[TABLE - FILE0 + (b - 2) * 2:TABLE - FILE0 + (b - 2) * 2 + 2].decode('cp932') for b in range(2, 0xF6)}


def decode_code(s, tab):
    out, i = [], 0
    while i < len(s):
        b = s[i]
        if b == 1:
            out.append('{%02x}' % s[i + 1]); i += 2
        elif b in tab:
            out.append(tab[b]); i += 1
        else:
            return None
    return ''.join(out)


def decode_raw(s):
    try:
        t = s.decode('cp932')
    except UnicodeDecodeError:
        return None
    return t if all(ord(c) >= 0x3000 or c in ' …' for c in t) else None


def strings(d):
    out, a = [], TEXT_LO
    while a < TEXT_HI:
        if d[a - FILE0] == 0:
            a += 1; continue
        e = a
        while d[e - FILE0]:
            e += 2 if d[e - FILE0] == 1 else 1  # 01 xx: xx is raw, even a NUL
        out.append((a, d[a - FILE0:e - FILE0]))
        a = e + 1
    return out


def referenced(d):
    hw = lambda a: struct.unpack_from('<H', d, a - FILE0)[0]
    return {BASE + 2 * hw(p) for p in range(BASE + 2, TEXT_LO, 2)}


def rows(d=None):
    d = d or open(EXE, 'rb').read()
    tab = table(d)
    ss = strings(d)
    refd = referenced(d)
    res, head = [], None
    for i, (a, s) in enumerate(ss):
        if a in refd or head is None:
            head = a
        nxt = ss[i + 1][0] if i + 1 < len(ss) else TEXT_HI
        raw = decode_raw(s)
        code = decode_code(s, tab)
        # word-list strings are raw Shift-JIS; everything else decodes through the table
        if re.fullmatch(rb'(T\d\d \d\d|OPED \w\w)', s):  # scene/file ids like "OPED OP", "T01 01": not text
            # (other all-ASCII strings are text whose codes happen to be printable: ">+>,1" = だれだろ？)
            kind, jp = 'ascii', s.decode()
        elif raw is not None and (code is None or 0x800C818E <= a < 0x800C8714):
            kind, jp = 'raw', raw
        elif code is not None:
            kind, jp = 'code', code
        else:
            kind, jp = 'bin', s.hex()
        res.append((a, head, kind, nxt - a, jp))
    return res


def main():
    old = {}
    if os.path.exists(TSV):
        for line in open(TSV, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 6 and not line.startswith('#'):
                old[p[0]] = p[5]
    out = ['# addr\tblock\tkind\tslot\tjapanese\tenglish\n']
    for a, h, k, n, jp in rows():
        out.append(f'{a:08x}\t{h:08x}\t{k}\t{n}\t{jp}\t{old.get(f"{a:08x}", "")}\n')
    open(TSV, 'w', encoding='utf-8').write(''.join(out))
    print(len(out) - 1, 'strings')


if __name__ == '__main__':
    main()
