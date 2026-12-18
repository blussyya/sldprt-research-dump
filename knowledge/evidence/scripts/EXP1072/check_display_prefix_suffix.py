"""Check the common 32 bytes after the optional rotation."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'EXP183'))
from arrays import inputs


def main():
    fixtures, maps, witness = map(Path, sys.argv[1:])
    pending = defaultdict(list)
    for row in json.loads(witness.read_text())['rows']:
        pending[tuple(row[:2])].append(row)
    counts = defaultdict(Counter)
    rows = []
    for fixture in inputs(fixtures, maps):
        for stream in fixture['streams']:
            data = stream['data']
            key = fixture['sha'], stream['id']
            for row in pending.pop(key, ()):
                code, q = row[2:4]
                wide = row[12]
                x, y, z, scale = struct.unpack_from('<4d', data, q - 57)
                finite = all(map(math.isfinite, (x, y, z)))
                nonzero = finite and bool(x or y or z)
                unit = scale == 1.0
                shifted = any(
                    struct.unpack_from('<d', data, q - 33 + d)[0] == 1.0
                    for d in (-4, -2, 2, 4)
                )
                count = counts[wide]
                count.update(rows=1, finite=finite, nonzero=nonzero, unit=unit, shifted=shifted)
                rows.append([*key, code, q, wide, finite, nonzero, unit, shifted])
    if pending:
        raise ValueError('missing fixture streams')
    print(json.dumps(dict(groups=sorted(counts.items()), rows=sorted(rows)), indent=1))


if __name__ == '__main__':
    main()
