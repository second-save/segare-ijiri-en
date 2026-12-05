"""Merge addr<TAB>english files into text/script.tsv column 6. Usage: merge_script.py FILE.tsv..."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, 'text', 'script.tsv')
en = {}
for f in sys.argv[1:]:
    for line in open(f, encoding='utf-8'):
        if line.strip() and not line.startswith('#'):
            a, e = line.rstrip('\n').split('\t', 1)
            en[a.strip().lower()] = e
out, n = [], 0
for line in open(TSV, encoding='utf-8'):
    p = line.rstrip('\n').split('\t')
    if not line.startswith('#') and p[0] in en:
        p = p[:5] + [en.pop(p[0])]; n += 1
        line = '\t'.join(p) + '\n'
    out.append(line)
open(TSV, 'w', encoding='utf-8').write(''.join(out))
print(n, 'merged; unknown:', ' '.join(sorted(en)) or 'none')
