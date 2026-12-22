import base64, json, re, struct, sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

s,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
b=rank.read_bytes()
ledger=json.loads((s/'EXP2237/ledger.json').read_bytes())
assert sha256(b).hexdigest()==ledger['rankSHA256']
R=[]
for row in json.loads(b)['rows']:
    h,i,c,a,z,l,r,n,k=row
    if k=='Config-N-ResolvedFeatures' and (l,r)==('copiedNamingLink.savedSecond','copiedNamingLink.shortTag') and z-a==32:
        R.append(row)
assert len(R)==176
known=defaultdict(list)
for h,i,j,W in json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((x,y) for x,y,*_ in W)
for n in (2186,2194,2198,2215,2236):
    for h,i,x,y,*_ in json.loads((s/f'EXP{n}/proposal.json').read_bytes()):
        known[h[:8],i].append((x,y))
assert all(z<=x or y<=a for h,i,c,a,z,*_ in R for x,y in known[h[:8],i])
if mode=='scope':
    print(json.dumps(dict(rows=R),separators=(',',':')))
    sys.exit()
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in R: W[h,i].append((a,n,c))
original={h for h,*_ in json.loads(b)['rows']}
name=struct.Struct('<HHHHII')
def frame(b,p):
    if p<0 or p+16>len(b):return None
    x,y,f,d,k,t=name.unpack_from(b,p)
    if not(0x8000<=x<0xffff and y==0 and 0x8000<=f<0xffff and 0<d<0x7fff and 0<k<0x7fff and 700000000<=t<=2000000000):
        return None
    return f,d
out=[]
for h,c,rs in map(json.loads,sys.stdin):
    if mode=='net' and h in original:continue
    for i,n,v in rs:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=base64.b64decode(v)
        if mode=='original':
            aa=W.pop((h,i),[])
            assert all(z==len(b) and cc==c for a,z,cc in aa)
            aa=[a for a,_,_ in aa]
        else:
            aa=[x.start()-8 for x in re.finditer(rb"(?=\x00\x00\x00\x00.[\x80-\xfe]\x00\x00)",b,re.S) if x.start()>=20]
        for a in aa:
            if a<16 or a+48>len(b): continue
            f=[frame(b,a+d) for d in (-16,12,28)]
            u,w,q=struct.unpack_from('<III',b,a)
            guard=f[0] is not None and f[0]==f[1]==f[2] and 0<u<=4096 and 0<w<=4096 and q==0
            if mode=='net' and not guard: continue
            out.append(dict(h=h,i=i,c=c,cfg=int(m[1]),a=a,z=a+32,guard=guard,digest=sha256(b).hexdigest()))
if mode=='original': assert not W
print(json.dumps(dict(rows=sorted(out,key=lambda x:(x['h'],x['i'],x['a']))),separators=(',',':')))
