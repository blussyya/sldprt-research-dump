"""Read the contour frame and check the receiving sketch interval."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 195, 203, 225, 406)]
from arrays import inputs
from broader_sketch_arrays import broad
from feature_nodes import candidates, features_tag
from parameters import keyword
from placements import planes

SENTINELS = re.compile(re.escape(struct.pack('<2i', -12345, -12345)))
SIGNS = struct.pack('<4d', -1., 1., 1., -1.)
EPS = 1e-12


def doubles(data, offset, count):
    return struct.unpack_from(f'<{count}d', data, offset)


def rotation(matrix):
    if not all(map(math.isfinite, matrix)):
        return False
    rows = [matrix[i:i+3] for i in (0, 3, 6)]
    if any(abs(sum(x*y for x,y in zip(a,b))-(i == j)) > EPS
           for i,a in enumerate(rows) for j,b in enumerate(rows)):
        return False
    a, b, c = rows
    d = sum(a[i]*(b[(i+1)%3]*c[(i+2)%3]-b[(i+2)%3]*c[(i+1)%3]) for i in range(3))
    return abs(d-1.) <= EPS


def source_lines(data, arrays, start, end):
    lines = []
    for a, z, points, (segments, _) in arrays:
        if not start < a < z < end:
            continue
        for _, offset, _, payload, _, _ in segments:
            u, v, flag = struct.unpack_from('<3H', data, payload)
            if max(u,v) >= len(points) or u == v or flag != 1:
                continue
            pair = tuple(doubles(data, points[i][3]+2, 2) for i in (u,v))
            if all(math.isfinite(x) and abs(x) < 20 for pt in pair for x in pt) and math.dist(*pair) > 1e-6:
                lines.append([offset, pair])
    return lines


def run(root, maps, local):
    rows = []
    counts = Counter()
    for fixture in inputs(root, maps):
        code = fixture['version']
        if not 4500 <= code <= 19000:
            continue
        named = {s['name']:s for s in fixture['streams']}
        kinds = {s['type']:s for s in fixture['streams']}
        keys = kinds.get('KeyWords', kinds.get('KeyWords__ZLB'))
        names = keyword(keys)[0] if keys else {}
        for stream in fixture['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            data = stream['data']
            lw = named.get(stream['name'].replace('ResolvedFeatures','LWDATA'))
            try:
                listed = planes(lw, code) if lw else {}
            except (AssertionError, IndexError, struct.error, UnicodeError):
                listed = {}
            info = None
            for m in SENTINELS.finditer(data):
                a = m.start()
                if data[a+8:a+24] != struct.pack('<4I', 0,code,0,0) or a+316 > len(data):
                    continue
                counts['sentinelAndCode'] += 1
                if data[a+24:a+56] != SIGNS:
                    continue
                counts['signedFour'] += 1
                p = a+184
                if data[p] != 1:
                    continue
                vector = doubles(data,p+1,13)
                matrix, translation = vector[:9], vector[9:12]
                if not rotation(matrix) or vector[12] != 1. or not all(map(math.isfinite,translation)):
                    continue
                matched = [i for i,(_,normal,M,T) in listed.items()
                           if math.dist(matrix,M)<=EPS and math.dist(translation,T)<=EPS
                           and math.dist(matrix[2::3],normal)<=EPS]
                shifted = [d for d in (-4,-2,2,4) if
                           data[p+1+d:p+105+d] == data[p+1:p+105]]
                if info is None:
                    try:
                        order = sorted((at,ident,names[ident,name])
                                       for at,_,ident,name in candidates(data,features_tag(data))
                                       if (ident,name) in names) if names else []
                    except (AssertionError, IndexError, struct.error, UnicodeError):
                        order = []
                    info = order, [v[0] for v in order], list(broad(data,code))
                order, starts, arrays = info
                q = bisect_right(starts,p)-1
                owner = order[q][1:] if q >= 0 else None
                start = order[q][0] if q >= 0 else 0
                end = order[q+1][0] if q+1 < len(order) else len(data)
                origin = [-sum(x*y for x,y in zip(matrix[j:j+3],translation)) for j in (0,3,6)]
                copies = []
                pattern = data[p+1:p+97]
                x = data.find(pattern,start)
                while 0 <= x < end:
                    if x != p+1:
                        on = doubles(data,x-49,6) if x>=49 else (0.,)*6
                        pose = x>0 and data[x-1]==1 and math.dist(on[:3],origin)<=EPS and math.dist(on[3:],matrix[2::3])<=EPS
                        copies.append([x,bool(pose)])
                    x = data.find(pattern,x+1)
                lines = source_lines(data,arrays,start,end)
                result = dict(file=fixture['sha'],stream=stream['id'],code=code,anchor=a,pose=p,
                              owner=owner,matchingPlanes=matched,planeList=len(listed),shifted=shifted,
                              otherCopies=copies,zero=translation==(0.,0.,0.),lineCount=len(lines),
                              spanSHA256=sha256(data[p:p+105]).hexdigest())
                if local:
                    result.update(sketchLines=lines,rotation=matrix,translation=translation)
                rows.append(result)
    rows.sort(key=lambda r:(r['file'],r['stream'],r['pose']))
    return dict(counts=counts,rows=rows)


if __name__ == '__main__':
    a, b = map(Path,sys.argv[1:3])
    print(json.dumps(run(a,b,'--local-geometry' in sys.argv[3:]),indent=1,sort_keys=True))
