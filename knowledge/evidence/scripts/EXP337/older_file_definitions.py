"""EXP-337. Locate strings inside the older nested file-definition objects."""
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 330)]
from feature_nodes import inputs
from external_document_spans import EXTERNAL, WIDE, declaration, read_string

FILEDEF = declaration('moObjFileDef_c')
HANDLE = declaration('moCStringHandle_c')


def main(root, maps, dest):
    rows = []
    counts = defaultdict(Counter)
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if code not in (1950, 3400):
            continue
        c = counts[code]
        for s in f['streams']:
            if s['type'] not in ('Config-N', 'CMgr'):
                continue
            b = s['data']
            for hit in re.finditer(re.escape(EXTERNAL + FILEDEF), b):
                c['nestedFileDefinitions'] += 1
                a, p = hit.start(), hit.end()
                k = p
                if code == 3400:
                    if not b.startswith(HANDLE, p):
                        continue
                    k += len(HANDLE)
                try:
                    first, title = read_string(b, k)
                    loc = first + (4 if code == 1950 else 6)
                    end, path = read_string(b, loc)
                    third = None
                    if code == 3400:
                        candidate = end + 22
                        stop, _ = read_string(b, candidate)
                        third = [candidate, stop]
                except (AssertionError, IndexError, UnicodeError, ValueError):
                    continue
                c['reachedPath'] += 1
                c['titleNonempty'] += bool(title)
                c['pathHasSeparator'] += ('\\' in path or '/' in path)
                c['partSuffix'] += path.casefold().endswith('.sldprt')
                c['thirdString'] += third is not None
                c['shiftedPathStart'] += sum(b[loc + j:loc + j + 3] == WIDE for j in (-2, 2))
                rows.append([d, s['id'], code, a, p, k, first, loc, end, third])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
