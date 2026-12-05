"""Which English script strings overflow their slot, and by how much: script_budget.py [OUT.tsv]
Writes addr<TAB>max_letters<TAB>japanese<TAB>english for strings to shorten (block = one slot shared by its list)."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import script_codec as sc, build, extract_script as xs

rows, outs, en = sc.outputs_from_tsv(build.encode_en)
words = sc.build_dict([o for k, o in outs.values() if k == 'code'])
d = {w: 2 + i for i, w in enumerate(words)}
blocks = collections.defaultdict(list)
for a, h, k, n, jp in rows:
    blocks[h].append((a, k, n, jp))
over, total_excess, need = [], 0, 0
for h, ms in blocks.items():
    size = sum(n for _, _, n, _ in ms)
    cost = {a: (len(b''.join(sc.encode(outs[a][1], d))) if k == 'code' else len(outs[a][1])) + 1 for a, k, n, jp in ms}
    tot = sum(cost.values())
    if tot > size:
        total_excess += tot - size
        ratio = size / tot
        for a, k, n, jp in ms:
            if a in en:
                import re
                cur = len(re.sub(r'\{..\}', '#', en[a]))  # a control code counts as one character
                over.append((a, max(1, int(cur * ratio * 0.92)), jp, en[a]))
print(f'{len(over)} strings in {sum(1 for h in blocks)} blocks overflow; excess {total_excess} bytes', file=sys.stderr)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(xs.ROOT, 'work', 'tr', 'shorten.tsv')
open(out, 'w', encoding='utf-8').write(''.join(f'{a:08x}\t{m}\t{j}\t{e}\n' for a, m, j, e in over))
