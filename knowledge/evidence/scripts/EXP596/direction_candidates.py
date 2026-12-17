"""EXP-596. Join blind one-depth cases to the end header's direction byte."""
import json
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP593'))
from end_condition_candidates import inputs, select


def main(root, maps):
    result = select(root, maps, extra_sketches=True)
    accepted = {}
    for r in result['rows']:
        if r[5] == 0 and len(r[10]) == 1:
            accepted[r[1], r[3]] = r
    rows = []
    for f in inputs(root, maps):
        for s in f['streams']:
            r = accepted.get((f['sha'], s['id']))
            if r is None:
                continue
            q, b = r[4], s['data']
            if b[q+2] != 1:
                continue
            # Read the two shifted little-endian words as negative controls.
            words = [struct.unpack_from('<I', b, q+p)[0] for p in (8, 10, 12)]
            rows.append([*r, words])
    print(json.dumps(dict(counts=result['counts'], rows=rows), sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
