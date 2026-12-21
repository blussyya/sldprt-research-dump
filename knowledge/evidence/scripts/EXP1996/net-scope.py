from pathlib import Path
from collections import defaultdict
import base64,json,lzma,re,struct,sys

P,F,O=map(Path,sys.argv[1:4])
by=defaultdict(set)
for h,c,i,a,z in json.loads(O.read_bytes())['rows']:by[c].add(z-a)
q=defaultdict(list)
for r in json.load(lzma.open(P/'EXP1448/checked.json.xz','rt'))['rows']:
    h=r['h'];c=r['code']
    if c in by and r['group']=='net' and (F/(h+'.sldprt')).is_file():q[c].append(h)
scope=[(h,c,-1,0,0)for c,hh in sorted(q.items())for h in sorted(set(hh))[:12]]
if len(sys.argv)==4:
    print(json.dumps(dict(rows=scope),separators=(',',':')))
    sys.exit(0)
d=dict(struct=struct)
s=(P/'EXP1921/pose.py').read_text()
exec(s[s.index('def u16('):s.index('def right(')],d)
left=d['left']
FACE=b'\xff\xff\x01\x00\x12\x00moFaceRefPlnData_c'
rows=[];counts=defaultdict(int)
for line in sys.stdin:
    h,c,r=json.loads(line)
    for i,n,v in r:
        if not n.endswith('ResolvedFeatures'):continue
        b=base64.b64decode(v)
        counts['ordinary streams']+=1
        for m in re.finditer(re.escape(FACE),b):
            z=m.start();counts['literal declarations']+=1
            depth=32 if c==4700 else 34 if c<=12000 else 38
            pt=z-depth
            if pt<24 or any(b[pt-24:pt]) or b[pt+24:z]!=bytes([4])+bytes(depth-25):continue
            counts['literal and tail']+=1
            widths=[w for w in sorted(by[c]) if left(b,z-w) and z-w<=pt-24]
            if len(widths)!=1:
                counts['no unique guarded left']+=1;continue
            rows.append((h,c,i,z-widths[0],z))
assert len(set(rows))==len(rows)
print(json.dumps(dict(rows=sorted(rows),counts=counts),sort_keys=True,separators=(',',':')))
