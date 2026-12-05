"""Extract the EXE's Japanese strings into text/exe.tsv: addr, capacity (bytes incl. NUL: the string's
4-byte-aligned allocation, never past the next non-zero byte), japanese, english.
A string = NUL-terminated run of Shift-JIS pairs and printable ASCII with at least 2 Japanese characters,
starting right after a NUL. Debug/error text (ERROR:, file paths) is skipped. Keeps the English column of an
existing file. Usage: extract_exe.py [OUT]"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, 'work', 'disc', 'SLPM_862.30')
BASE = 0x8000F800
# text region found in recon (docs/re/text.md); the packed word list at 0x800C818E is words.py
REGIONS = [(0x80010000, 0x80016700), (0x801502C0, 0x80150800)]  # .text strings, gp-relative .sdata
CHARSET = (0x80012924, 0x80012B24)


def strings(d, lo, hi):
    i = lo
    while i < hi:
        if (d[i - 1] != 0 and i % 4) or d[i] == 0:
            i += 1; continue
        j, jp = i, 0
        while j < hi and d[j]:
            b = d[j]
            if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC:
                if not (0x40 <= d[j + 1] <= 0xFC and d[j + 1] != 0x7F):
                    break
                j += 2; jp += 1
            elif 0x20 <= b < 0x7F or 0x01 <= b < 0x20:
                j += 1
            else:
                break
        if d[j] == 0 and jp >= 2:
            yield i, d[i:j]
            i = j + 1
        else:
            i = max(j, i + 1)


def show(s):
    """Shift-JIS bytes -> TSV text: control bytes as {xx}."""
    out, i = [], 0
    while i < len(s):
        b = s[i]
        if b < 0x20:
            out.append('{%02x}' % b); i += 1
        elif b < 0x80:
            out.append(chr(b)); i += 1
        else:
            out.append(s[i:i + 2].decode('cp932')); i += 2
    return ''.join(out)


def main(out):
    d = open(EXE, 'rb').read()
    old = {}
    if os.path.exists(out):
        for line in open(out, encoding='utf-8'):
            if line.startswith('#') or not line.strip():
                continue
            p = line.rstrip('\n').split('\t')
            old[p[0]] = p[3] if len(p) > 3 else ''
    rows = []
    for lo, hi in REGIONS:
        for off, s in strings(d, lo - BASE, hi - BASE):
            addr = BASE + off
            if CHARSET[0] <= addr < CHARSET[1] or s.startswith((b'ERROR', b'\\')) or b';1' in s:
                continue
            n = len(s) + 1
            alloc = (n + 3) & ~3 if addr % 4 == 0 else n
            end = off + len(s)
            while end < len(d) and d[end] == 0 and end - off < alloc:
                end += 1
            rows.append(f'{addr:08x}\t{end - off}\t{show(s)}\t{old.get(f"{addr:08x}", "")}')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('# addr\tcapacity(bytes incl. NUL)\tjapanese\tenglish  -- English is ASCII; each byte draws 8 px\n')
        f.write('\n'.join(rows) + '\n')
    print(len(rows), 'strings ->', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'text', 'exe.tsv'))
