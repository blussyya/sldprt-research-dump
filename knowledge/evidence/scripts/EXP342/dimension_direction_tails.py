"""EXP-342. Check two dimension tail forms after the shared settings."""
import gzip
import hashlib
import json
import math
import struct
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203,336)]
from feature_nodes import inputs
from post_favourite_settings import FIXED, WIDE_EMPTY, literal_class, load


def read_directions(b, p, limit):
    if p + 89 > limit or b[p] not in (0,1) or b[p+1:p+5] != b'\0\1\0\1':
        return None
    d = struct.unpack_from('<10d', b, p+5)
    if any(not math.isfinite(x) or abs(x)>1e6 for x in d):
        return None
    if d[2]!=0 or d[5]!=0 or max(abs(math.hypot(*d[j:j+3])-1) for j in (0,3)) > 1e-12:
        return None
    if b[p+86:p+89] != bytes(3):
        return None
    return [(p,p+5,'directionFlags'),(p+5,p+53,'unitDirections'),(p+53,p+85,'fourDoublesUnknown'),
            (p+85,p+89,'directionTrailerUnknown')]


def read_long(b, p, q, limit):
    if q+4 > limit or b[q:q+4] != WIDE_EMPTY:
        return None
    data = q-54
    x = struct.unpack_from('<6d',b,data)
    if any(not math.isfinite(v) or abs(v)>1e6 for v in x):
        return None
    return [(p,data,'longFieldsUnknown'),(data,data+48,'sixDoublesUnknown'),(data+48,q,'longWordsUnknown'),
            (q,q+4,'emptyCString')], x


def main(root,maps,first,more,reverse,base,dest):
    starts = defaultdict(set)
    for fn in (first,more,reverse):
        for row in load(fn):
            starts[row[0],row[1]].add(row[3])
    tails = defaultdict(list)
    for row in load(base):
        tails[row[0],row[1]].append(row[3])
    c, rows = defaultdict(Counter), []
    for f in inputs(root,maps):
        code, d = f['version'],f['sha']
        if code not in FIXED:
            continue
        for s in f['streams']:
            key = d,s['id']
            if key not in tails:
                continue
            b = s['data']
            known = sorted(starts[key])
            for a in tails[key]:
                item = c[code]
                i = bisect_right(known,a)
                limit = known[i] if i<len(known) else len(b)
                p = a + (318 if code<9000 else 370 if code<11000 else 374)
                q = a + (424 if code<9000 else 476 if code<11000 else 480)
                item['commonTails'] += 1
                spans = read_directions(b,p,limit)
                if spans:
                    end = spans[-1][1]
                    if literal_class(b,p,end):
                        item['directionsRejectedLiteral'] += 1
                        continue
                    item['directionForms'] += 1
                    item['directionNextMatches'] += end==limit and i<len(known)
                    item['directionShiftMinus2'] += read_directions(b,p-2,limit) is not None
                    item['directionShiftPlus2'] += read_directions(b,p+2,limit) is not None
                    rows.append([d,s['id'],code,a,end,'directions',spans])
                    continue
                long = read_long(b,p,q,limit)
                if long is None:
                    continue
                spans,x = long
                last = spans[-1][1]
                if literal_class(b,p,last):
                    item['longRejectedLiteral'] += 1
                    continue
                item['longForms'] += 1
                item['twoZeroZFields'] += x[2]==x[5]==0
                item['notAllSixZero'] += any(x)
                item['stringShiftMinus2'] += b[q-2:q+2]==WIDE_EMPTY
                item['stringShiftPlus2'] += b[q+2:q+6]==WIDE_EMPTY
                width = 12 if code<9000 else 16 if code<=13000 else 18 if code<=15000 else 22
                expected = q+width
                if i<len(known) and expected==limit and not literal_class(b,last,expected):
                    item['longNextMatches'] += 1
                    spans.append((last,expected,'longTrailerUnknown'))
                    last = expected
                rows.append([d,s['id'],code,a,last,'long',spans])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    totals=Counter()
    for v in c.values():
        totals.update(v)
    print(json.dumps(dict(totals=totals,byCode=c,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
