"""Find short nested face names for indexed shells and curve patterns."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{x}') for x in (183, 203)]
from arrays import inputs
from feature_nodes import xml


def main(root, maps):
    profiles, rows = [], []
    for f in inputs(root, maps):
        keywords = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
        names = {int(n.get('id')): n.get('Type') or n.tag
                 for n in xml(keywords) if (n.get('id') or '').isdecimal()}
        indexed = {n: typ for n, typ in names.items() if typ in ('CrvPattern', 'Shell')}
        if not indexed:
            continue
        profiles.append([f['sha'], f['version'], Counter(indexed.values())])
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            for fid, typ in sorted(indexed.items()):
                for m in re.finditer(re.escape(struct.pack('<I', fid)), b):
                    start = m.start()-8
                    if start < 0 or start+48 > len(b):
                        continue
                    outer, context, fr, doc, owner, stamp, child, inner, fr2, doc2, seed, second, key, x, y, ordinal = (
                        struct.unpack_from('<4H2I4H6I', b, start))
                    if not (0x8000 <= outer < 0xffff and 0x8000 <= child < 0xffff and 0x8000 <= fr < 0xffff
                            and fr == fr2 and doc == doc2 and not context and not inner and owner == fid
                            and seed in names and 0 < key < 10000000 and stamp and second):
                        continue
                    if ordinal > 32767 and x not in (0, 0xffffffff) and y != 0:
                        continue
                    rows.append(dict(file=f['sha'], code=f['version'], stream=s['id'], start=start,
                                     family=typ, outer=outer, child=child, owner=owner, ownerSecond=stamp,
                                     seed=[seed, second, key], tail=[x, y], ordinal=ordinal))
    print(json.dumps(dict(profiles=profiles, rows=rows), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
