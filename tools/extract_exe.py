"""Extract the EXE's drawable Japanese strings (main-font characters only, scan_font.py) into text/exe.tsv:
addr, capacity (bytes incl. NUL: the string's 4-byte-aligned allocation, never past the next non-zero byte),
japanese, english (empty). Keeps the English column of an existing file. Usage: extract_exe.py [OUT]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from scan_font import charset, scan

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, 'work', 'disc', 'SLPM_862.30')
BASE = 0x8000F800
# text regions found in recon (docs/re/text.md); outside them the scan hits code and image data
REGIONS = [(0x80010000, 0x80016700)]  # the packed word list at 0x800C818E is words.py


def main(out):
    d = open(EXE, 'rb').read()
    cs = charset(EXE)
    old = {}
    if os.path.exists(out):
        for line in open(out, encoding='utf-8'):
            if line.startswith('#') or not line.strip():
                continue
            p = line.rstrip('\n').split('\t')
            old[p[0]] = p[3] if len(p) > 3 else ''
    rows = []
    for off, s in scan(d, cs, 2):
        addr = BASE + off
        if not any(a <= addr < b for a, b in REGIONS):
            continue
        if off and d[off - 1] != 0:      # must start a string, not continue one with ASCII in front
            continue
        if s == d[0x80012924 - BASE:0x80012924 - BASE + len(s)]:
            continue                      # the charset table itself
        n = len(s) + 1
        alloc = (n + 3) & ~3 if addr % 4 == 0 else n
        end = off + len(s)
        while end < len(d) and d[end] == 0 and end - off < alloc:
            end += 1
        cap = end - off
        rows.append(f'{addr:08x}\t{cap}\t{s.decode("cp932")}\t{old.get(f"{addr:08x}", "")}')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('# addr\tcapacity(bytes incl. NUL)\tjapanese\tenglish  -- English is ASCII; each byte draws 8 px\n')
        f.write('\n'.join(rows) + '\n')
    print(len(rows), 'strings ->', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'text', 'exe.tsv'))
