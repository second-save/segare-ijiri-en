"""Mini-game overlay (BDGAME/*.BDM) strings -> text/bdm.tsv (file, offset, capacity, japanese, english).
Only the string block at the top of each overlay (before its code). Keeps existing English on re-run."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from extract_exe import show

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['BAL', 'INBE', 'MON', 'NHK', 'RAN']
TOP = 0x500  # strings live below this in every overlay
TSV = os.path.join(ROOT, 'text', 'bdm.tsv')


def is_sjis_text(s):
    i = 0
    while i < len(s):
        b = s[i]
        if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF:
            if i + 1 >= len(s):
                return False
            i += 2
        elif (b < 0x20 and b not in (1, 10)) or 0xA1 <= b <= 0xDF:  # control byte or half-width kana: code
            return False
        else:
            i += 1
    return any(b >= 0x81 for b in s)


def ok(s):
    try:
        show(s); return True
    except UnicodeDecodeError:
        return False


def strings(d):
    o = 0
    while o < TOP:
        if d[o] and (o == 0 or d[o - 1] == 0):
            e = d.index(b'\0', o)
            s = d[o:e]
            if (not ok(s) or o & 1) and len(s) > 2 and ok(s[1:]) and s[1] in (0x81, 0x82, 0x83):  # stray byte before it
                o += 1; s = s[1:]
            if len(s) >= 4 and is_sjis_text(s) and ok(s):
                cap = e + 1
                while cap < len(d) and d[cap] == 0:
                    cap += 1
                yield o, cap - o, s
            o = e
        o += 1


def main():
    old = {}
    if os.path.exists(TSV):
        for line in open(TSV, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 5 and not line.startswith('#'):
                old[(p[0], p[1])] = p[4]
    rows = ['# file\toffset\tcapacity (bytes incl. NUL)\tjapanese\tenglish (BAL/INBE: drawn full-width)\n']
    for f in FILES:
        d = open(os.path.join(ROOT, 'work', 'disc', 'BDGAME', f + '.BDM'), 'rb').read()
        for o, cap, s in strings(d):
            k = (f, f'{o:x}')
            rows.append(f'{f}\t{o:x}\t{cap}\t{show(s)}\t{old.get(k, "")}\n')
    open(TSV, 'w', encoding='utf-8').write(''.join(rows))
    print(len(rows) - 1, 'strings')


if __name__ == '__main__':
    main()
