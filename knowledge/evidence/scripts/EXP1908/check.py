from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,gzip,json,math,re,struct,sys
s=Path(sys.argv[1]);mode=sys.argv[2];check=json.load(open(sys.argv[3]))
sys.path.insert(0,str(s/'EXP1220'))
from check_legacy_release_prefixes import history_versions
marker=b'\xff\xff\x01\x00\x12\x00moBBoxCenterData_c'
f64=struct.Struct('<4d')
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
def scan(b):
    for m in re.finditer(re.escape(marker),b):
        q=m.end()
        if q+50>len(b) or U(b,q)!=1:continue
        v=f64.unpack_from(b,q+4)
        if not (all(math.isfinite(x) and abs(x)<10 for x in v) and v[-1]>1e-8 and max(map(abs,v[:3]))>1e-12):continue
        n=H(b,q+44);end=q+46+4*n
        if not (n<=1024 and end+6<=len(b) and H(b,end+4) not in (0x7fff,0xffff)):continue
        yield [m.start(),q,q+4,n,end,end+4]
original=set()
with gzip.open(s/'EXP249/ranges.json.gz') as f:
    for h,i,c,kind,at,body,end,footer,*_ in json.load(f):
        if kind=='declared':original.add((h,i,c,at,body,end,footer))
P=defaultdict(list)
for p in check['rows']:P[p['h']].append(p)
out=[];files=set();streamDigests=Counter();totals=Counter(check['counts'])
shifts=(-4,-2,2,4)
for line in sys.stdin:
    h,c,rows=json.loads(line)
    if h not in P:continue
    hist=[base64.b64decode(b) for _,n,b in rows if n.split('/')[-1]=='History']
    his=set().union(*(history_versions(b) for b in hist))
    d={i:(n,base64.b64decode(b)) for i,n,b in rows if n.endswith('-ResolvedFeatures')}
    for r in P.pop(h):
        i,a,z=r['i'],r['a'],r['z'];n,b=d[i];dig=sha256(b).hexdigest()
        assert dig==r['rfSHA256'] and c==r['c'] and r['scope']==int(re.search(r'Config-(\d+)',n)[1])
        literals=list(scan(b));streamDigests[h,i,dig]+=1
        for x,y,*rest in r['candidates']:
            assert a<=x<x+32<=y<y+32<=z and b[x:x+32]==b[y:y+32] and rest[-2]==0
            release,zero,flag=struct.unpack_from('<III',b,z)
            boundary=release in his and 0<release<=c and zero==0 and flag in (0,128,524416) and b[z+12:z+48]==bytes(36)
            witnesses=[t for t in literals if t[2]+32<=a or t[2]>=z if b[t[2]:t[2]+32]==b[x:x+32]]
            cross=[t for t in witnesses if (h,i,c,t[0],t[1],t[4],t[5]) in original]
            checks=[sum(b[p+j:p+j+32]==b[t[2]:t[2]+32] for p in (x,y) for t in literals)
                    +sum(b[p:p+32]==b[t[2]+j:t[2]+j+32] for p in (x,y) for t in literals) for j in shifts]
            good=boundary and bool(cross if mode=='original' else witnesses) and not any(checks)
            totals['strictRelease']+=boundary
            totals['hasLiteral']+=bool(literals)
            totals['sameStreamLiteralMatch']+=bool(witnesses)
            totals['good']+=good
            totals['earlierOnGood']+=good and release<c
            totals['nakedShifts']+=sum(checks)
            files.add(h)
            out.append([h,i,c,r['scope'],a,z,x,y,dig,release if boundary else None,len(literals),witnesses,cross,checks,good])
assert not P
print(json.dumps(dict(counts=totals,pairedFiles=len(files),streams=len(streamDigests),rows=sorted(out)),separators=(',',':'),sort_keys=True))
