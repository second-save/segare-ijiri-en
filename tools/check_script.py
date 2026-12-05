"""Check English for text/script.tsv: check_script.py [FILE.tsv] (addr<TAB>english rows; default text/script.tsv).
Rules: control codes ({02}, {11}, ...) kept in the same order; ASCII only (plus the symbols ○△□＊鳩上下感擬米);
each line ({01} = line break) at most WIDTH letters, WIDTH = 2 x max(8, longest Japanese line);
at most one more line than the Japanese. Exit 1 on any error."""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYMBOLS = set('○△□＊鳩上下感擬米…')


def jp_rows():
    out = {}
    for line in open(os.path.join(ROOT, 'text', 'script.tsv'), encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if not line.startswith('#') and len(p) >= 5:
            out[p[0]] = p
    return out


def plain(s):
    return re.sub(r'\{..\}', '', s)


def check(addr, jp_row, en):
    errs = []
    kind, jp = jp_row[2], jp_row[4]
    if kind not in ('code', 'raw'):
        return [f'{addr}: {kind} string, leave it']
    jc = [c for c in re.findall(r'\{(..)\}', jp) if c != '01']
    ec = [c for c in re.findall(r'\{(..)\}', en) if c != '01']
    if jc != ec:
        errs.append(f'{addr}: control codes {jc} -> {ec}')
    bad = [c for c in plain(en) if not (0x20 <= ord(c) < 0x7F or c in SYMBOLS)]
    if bad:
        errs.append(f'{addr}: non-ASCII {"".join(bad)}')
    jl, el = jp.split('{01}'), en.split('{01}')
    width = 2 * max(8, max(len(plain(x)) for x in jl))
    for x in el:
        n = sum(2 if c in SYMBOLS else 1 for c in plain(x))
        if n > width:
            errs.append(f'{addr}: line "{plain(x)}" is {n} letters, max {width}')
    if len(el) > len(jl) + 1:
        errs.append(f'{addr}: {len(el)} lines, Japanese has {len(jl)}')
    return errs


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'text', 'script.tsv')
    rows = jp_rows()
    errs, n = [], 0
    for line in open(src, encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if line.startswith('#') or not line.strip():
            continue
        addr, en = (p[0], p[5] if len(p) > 5 else '') if len(p) > 2 else (p[0], p[1])
        if not en:
            continue
        if addr not in rows:
            errs.append(f'{addr}: no such string'); continue
        n += 1
        errs += check(addr, rows[addr], en)
    print('\n'.join(errs) or f'ok ({n} strings)')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
