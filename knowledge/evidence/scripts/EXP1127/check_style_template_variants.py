"""Compare complete gaps between checked style fonts across three corpora."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / name) for name in ('EXP183','EXP550')]
from arrays import inputs
from dimension_style_tails import ENV, REL, fonts


def main(*paths):
    seen = defaultdict(lambda: defaultdict(list))
    for name, root, maps in zip(('original','held','net'), paths[::2], paths[1::2], strict=True):
        for f in inputs(root, maps):
            digest, code = f['sha'], f['version']
            for s in f['streams']:
                if s['type'] != 'Config-N':
                    continue
                b, i = s['data'], s['id']
                a = b.find(REL)
                z = b.find(ENV, a+len(REL)) if a >= 0 else -1
                if z < 0:
                    continue
                sequence = list(fonts(b, a+len(REL), z, 68 if code >= 17000 else 64))
                for j, ((_, p), (q, _)) in enumerate(zip(sequence, sequence[1:])):
                    if not 32 <= q-p <= 2000:
                        continue
                    key = sha256(b[p:q]).hexdigest()
                    shift = [sha256(b[p+t:q+t]).hexdigest() == key for t in (-2,2)]
                    seen[q-p, key][name].append([digest, i, code, j, p, q, shift])
    previous = {v[3] for v in json.loads((BASE / 'EXP1026' / 'templates.json').read_text()).values()}
    widths = defaultdict(Counter)
    counts = Counter()
    kept = []
    for (width, key), groups in sorted(seen.items()):
        if not groups.get('original'):
            continue
        sets = {k: {r[0] for r in v} for k, v in groups.items()}
        peer = sets.get('held', set()) | sets.get('net', set())
        original = groups['original']
        n = len(original)
        bucket = widths[width]
        bucket['orig'] += n
        if key in previous:
            bucket['alreadyChecked'] += n
            continue
        codes = {r[2] for v in groups.values() for r in v}
        distinct = set.union(*sets.values())
        if len(distinct) < 3 or not peer-sets['original'] or len(codes) < 2:
            continue
        if any(any(r[-1]) for v in groups.values() for r in v):
            counts['rejectedShiftAlias'] += 1
            continue
        bucket['templates'] += 1
        bucket['records'] += n
        bucket['bytesBeforeAtlasJoin'] += n*width
        counts['templates'] += 1
        for corpus, rows in groups.items():
            counts['checked'+corpus.title()] += len(rows)
        kept.append(dict(width=width,sha256=key,codeCount=len(codes),counts={k:len(v) for k,v in groups.items()},
                         files={k:len(v) for k,v in sets.items()},rows=sorted(original),
                         examples=[min(groups[k]) for k in ('held','net') if k in groups]))
    print(json.dumps(dict(counts=counts,widths=widths,templates=kept), sort_keys=True, separators=(',',':')))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
