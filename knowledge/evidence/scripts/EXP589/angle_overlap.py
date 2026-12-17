"""Match alternate parameter footers to the geometry checks in EXP-566."""
import json
import lzma
import sys
from collections import Counter
from pathlib import Path


def main(variants, angles):
    mapped = {}
    for sha, i, fields in json.loads(lzma.decompress(variants.read_bytes())):
        start, = [a for a, _, k in fields if k == 'storedF64']
        end, = [z for _, z, k in fields if k == 'threeFooterWordsUnknown']
        mapped[sha, i, start] = end
    stats = Counter()
    for sha, i, _, _, _, p, q, z, value in json.loads(angles.read_bytes()):
        stats['geometryCheckedAngles'] += 1
        at = mapped.get((sha, i, p))
        if at is not None:
            stats['sameF64Offset'] += 1
            stats['sameSelectorOffset'] += at == z and at-2 == q
            if at == z and at-2 == q:
                stats['selectorValue'+str(value)] += 1
    return stats


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
