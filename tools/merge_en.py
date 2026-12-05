"""Merge an `addr<TAB>english` file into text/exe.tsv (column 4). Usage: merge_en.py EN.tsv [TSV]"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1]
tsv = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'text', 'exe.tsv')
en = {}
for line in open(src, encoding='utf-8'):
    if line.strip():
        a, e = line.rstrip('\n').split('\t', 1)
        en[a] = e
out, seen = [], set()
for line in open(tsv, encoding='utf-8'):
    p = line.rstrip('\n').split('\t')
    if not line.startswith('#') and len(p) >= 3 and p[0] in en:
        p = p[:3] + [en[p[0]]]; seen.add(p[0])
        line = '\t'.join(p) + '\n'
    out.append(line)
open(tsv, 'w', encoding='utf-8').write(''.join(out))
missing = set(en) - seen
print(len(seen), 'merged;', 'not in tsv:', ' '.join(sorted(missing)) if missing else 'none')
