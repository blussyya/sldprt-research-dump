"""Compare the literal reference wrapper with its indexed axis geometry."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B / name) for name in ('EXP620', 'EXP815')]
from reference_axis_spans import lightweight_axes, axis_test
from read_revolved_controls import inputs, features_tag, candidates, xml, tag, body_width, LR, END

REF = LR+tag('moCompRefAxis_c')
T = 1e-9


def main(root, maps):
    counts, rows = Counter(), []
    for f in inputs(root, maps):
        code = f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures' or REF not in s['data']:
                continue
            b = s['data']
            try:
                other = next(v for v in f['streams'] if v['name'] == s['name'].rsplit('-', 1)[0]+'-LWDATA')
                axes = {a[0]: a[1:] for a in lightweight_axes(other['data'])}
                kw = next(q for q in f['streams'] if q['type'] in ('KeyWords', 'KeyWords__ZLB'))
                names = {(int(x.get('id')), x.get('Name')) for x in xml(kw) if x.get('id') and x.get('Name')}
                F = [(p, k, n) for p, _, k, n in candidates(b, features_tag(b)) if (k,n) in names]
            except (AssertionError, IndexError, KeyError, StopIteration, UnicodeError, ValueError, struct.error):
                continue
            for m in re.finditer(re.escape(REF), b):
                a = m.end()
                j = max((k for k, v in enumerate(F) if v[0] < m.start()), default=-1)
                if j < 0:
                    continue
                stop = F[j+1][0] if j+1 < len(F) else len(b)
                z = b.find(END, a, stop)
                if z < 0:
                    continue
                counts['literalPair'] += 1
                t = a+2+body_width(code)
                u, form = struct.unpack_from('<HI', b, a)
                if not (0x8000<=u<0xffff and form == 2 and t+8 < z-57):
                    continue
                target = struct.unpack_from('<I', b, t)[0]
                owner = [k for k, (_, key, n) in enumerate(F[:j]) if key == target and axes.get(key, ('',))[0] == n]
                if len(owner) != 1:
                    continue
                k, = owner
                _, p0, p1, _, v, _ = axes[target]
                start, end = F[k][0], F[k+1][0]
                data = [p for p in range(start, end-112) if axis_test(b,p,p0,p1,v)]
                if len(data) != 1:
                    continue
                area, = data
                L, *X = struct.unpack_from('<7d', b, z-57)
                errors = (abs(L-math.dist(p0,p1)), math.dist(X[:3],p0),math.dist(X[3:],v))
                shifts = []
                for d in (-4,-2,2,4):
                    field = struct.unpack_from('<7d', b, z-57+d)
                    shifts.append(math.dist(field[1:4],p0)<=T and math.dist(field[4:],v)<=1e-10)
                counts['axisPayload'] += 1
                counts['fullMatch'] += errors[0]<=T and errors[1]<=T and errors[2]<=1e-10
                rows.append(dict(file=f['sha'],stream=s['id'],code=code,feature=F[j][1],axis=target,
                                 axisAt=area,axisIdAt=t,at=z-57,errors=errors,shifted=shifts))
    print(json.dumps(dict(counts=counts,rows=rows), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
