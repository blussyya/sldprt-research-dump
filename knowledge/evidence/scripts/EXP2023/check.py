"""Compare independently read Config-N view inventories with terminal manager words."""
from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

E = Path(sys.argv[1])
sys.path.insert(0, str(E/'EXP237'))
from annotation_views import A, MARK, V, group, trailer, standard_views

mode = sys.argv[2]
assert mode in ('original','net')
man = b'\xff\xff\x01\x00\x16\x00moPrtExplViewManager_c'
empty = bytes.fromhex('fffeff00')
records = set()
C = defaultdict(Counter)
observations = defaultdict(list)
rows = []
for line in sys.stdin:
    h,code,streams = json.loads(line)
    for i,name,encoded in streams:
        if '/History' in name or name == 'History':
            continue
        if not name.split('/')[-1].startswith('Config-') or not name.split('-')[-1].isdigit():
            continue
        assert (h,i) not in records
        records.add((h,i))
        b = b64decode(encoded)
        a = b.rfind(man)
        if a < 0 or len(b)-a not in (199,203,223,231):
            continue
        tail = b[a:]
        n = len(tail)
        rel = 83 if n in (199,203) else 87
        if tail[rel+18:rel+22] != empty or (tail[46:50] == empty) != (rel == 87):
            continue
        stats = C[n]
        stats['manager'] += 1
        stats['sameStreamEarlierManagerClass'] += man in b[:a]
        stats['annotationLiteralCountOne'] += b[:a].count(A) == 1
        stats['standardLiteralCountOne'] += b[:a].count(V) == 1
        vals = {}
        z = b.find(A,0,a)
        if z >= 2 and b[:a].count(A) == 1:
            count = int.from_bytes(b[z-2:z],'little')
            stats['annotationCensus'] += 1
            if 1 <= count <= 250:
                try:
                    width = 30 if code<10000 else 32 if code<12000 else 48
                    grp,p = group(b[:a],z,code,count,width)
                    ids = [x[-1] for x in grp]
                    form,t,high = trailer(b[:a],p,code,max(ids),count)
                    assert form and p<t<a and b.find(MARK,p,a) >= t
                    assert len(set(ids)) == count
                    if form in ('standard','custom'):
                        assert high in (max(ids),max(ids)+1)
                    vals.update(annotationCount=count,annotationFirstId=ids[0],
                                annotationLastId=ids[-1],annotationMaxId=max(ids))
                    if high is not None:
                        vals['annotationTrailerWord'] = high
                    stats['annotationDecoded'] += 1
                    stats['annotationForm.'+form] += 1
                except (AssertionError,ValueError,IndexError,struct.error):
                    stats['annotationRefused'] += 1
            else:
                stats['annotationRefused'] += 1
        z = b.find(V,0,a)
        if z >= 0 and b[:a].count(V) == 1:
            try:
                g = list(standard_views(b[:a],z,code))
                ids = [struct.unpack_from('<I',b,x[3]+85)[0] for x in g]
                assert ids == list(range(10))
                vals['standardViewCount'] = len(ids)
                vals['standardLastViewId'] = ids[-1]
                stats['standardDecoded'] += 1
            except (AssertionError,ValueError,IndexError,struct.error):
                stats['standardRefused'] += 1
        for role,v in vals.items():
            observations[n,role].append((v,tail,h,i))
        if vals:
            rows.append([h,i,n,code,a,sha256(tail).hexdigest(),sorted(vals)])
out = []
for (n,role),w in sorted(observations.items()):
    histogram = Counter(v for v,_,_,_ in w)
    candidates = []
    for width in (1,2,4):
        for p in range(28,n-width+1):
            matched = [v for v,t,_,_ in w if int.from_bytes(t[p:p+width],'little') == v]
            if matched:
                candidates.append([width,p,len(matched),len(set(matched)),len(matched)==len(w)])
    out.append([n,role,len(w),len(histogram),candidates])
print(json.dumps(dict(mode=mode,physicalConfigStreams=len(records),counts={k:dict(v) for k,v in C.items()},
                      viewChecks=out,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
