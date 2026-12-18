"""Read the short, empty-list bounding-box form and check typed copies."""
from bisect import bisect_right
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183,195,203)]
from arrays import inputs
from feature_nodes import candidates, features_tag
from parameters import keyword

NAME = b'moBBoxCenterData_c'
LITERAL = re.compile(re.escape(struct.pack('<3H',65535,1,len(NAME))+NAME))


def declared_values(b):
    out = []
    for m in LITERAL.finditer(b):
        a = m.end()
        if b[a:a+4] != bytes((1,0,0,0)) or a+50 > len(b):
            continue
        n = struct.unpack_from('<H',b,a+44)[0]
        q = a+46+4*n
        if n in (0,1) and b[q:q+4] == bytes(4):
            out.append((a,b[a+4:a+36],n))
    return out


def main(root,maps,local):
    results = []
    for f in inputs(root,maps):
        code = f['version']
        if not 4500 <= code <= 19000:
            continue
        mark = re.compile(re.escape(struct.pack('<I',code)+bytes(10)+bytes((1,0))))
        keyword_stream = next((q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if keyword_stream is None:
            continue
        known = keyword(keyword_stream)[0]
        for stream in f['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            data = stream['data']
            literals = declared_values(data)
            index = None
            rows = []
            for m in mark.finditer(data):
                a = m.end()
                if a+52 > len(data) or data[a+2:a+6] != bytes((1,0,0,0)):
                    continue
                tag = struct.unpack_from('<H',data,a)[0]
                if not 0x8001 <= tag < 0xffff or data[a+38:a+50] != bytes(12):
                    continue
                values = struct.unpack_from('<4d',data,a+6)
                if not all(math.isfinite(x) and abs(x)<100 for x in values) or values[-1]<1e-9:
                    continue
                if index is None:
                    try:
                        feature = sorted((a,i,known[i,n]) for a,_,i,n in candidates(data,features_tag(data))
                                         if (i,n) in known)
                    except (AssertionError, IndexError, struct.error, UnicodeError, ValueError):
                        feature = []
                    index = feature, [q[0] for q in feature]
                feature, at = index
                k = bisect_right(at,a)-1
                raw = data[a+6:a+38]
                n = struct.unpack_from('<H',data,a+46)[0]
                end = a+48+4*n
                row = dict(at=a,n=feature[k][1:] if k>=0 else None,featureAt=feature[k][0] if k>=0 else None,
                           shortTag=tag,count=n,validFooter=n in (0,1) and data[end:end+4]==bytes(4),
                           matchingLiterals=[(p,j) for p,v,j in literals if raw==v],
                           shifted=[d for d in (-4,-2,2,4) if data[a+6+d:a+38+d]==raw])
                if local:
                    row['values'] = values
                rows.append(row)
            if rows:
                results.append(dict(file=f['sha'],code=code,stream=stream['id'],rows=rows))
    print(json.dumps(sorted(results,key=lambda s:(s['file'],s['stream'])),indent=1,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:3]),'--local-geometry' in sys.argv[3:])
