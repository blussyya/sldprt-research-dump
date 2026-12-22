import base64, json, re, struct, sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

s,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
b=rank.read_bytes()
ledger=json.loads((s/'EXP2256/ledger.json').read_bytes())
assert sha256(b).hexdigest()==ledger['rankSHA256']
R=[]
for row in json.loads(b)['rows']:
    h,i,c,a,z,l,r,n,k=row
    if k=='Config-N-ResolvedFeatures' and (l,r)==('parameterDisplayTail.emptyCString','feature.name'):
        R.append(row)
assert len(R)==284 and sum(r[4]-r[3] for r in R)==45657
known=defaultdict(list)
for h,i,j,W in json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((x,y) for x,y,*_ in W)
for n in (2186,2194,2198,2215,2236,2243,2250,2253):
    for h,i,x,y,*_ in json.loads((s/f'EXP{n}/proposal.json').read_bytes()):
        known[h[:8],i].append((x,y))
intersections=[(h,i,x,y) for h,i,c,a,z,*_ in R for x,y in known[h[:8],i] if max(x,a)<min(y,z)]
assert set(intersections)=={(h,i,x,y) for h,i,x,y,*_ in json.loads((s/'EXP2236/proposal.json').read_bytes())}

if mode=='scope':
    print(json.dumps(dict(rows=R),separators=(',',':')))
    sys.exit()
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in R: W[h,i].append((c,a,z,n))
original={h for h,*_ in json.loads(b)['rows']}
from functools import lru_cache
import gzip

sys.path.insert(0,str(s/'EXP203'))
from feature_nodes import body,candidates,features_tag

index=defaultdict(dict)
for h,i,a,z,_,_,_,e,ident,*_ in json.load(gzip.open(s/'EXP203/ranges.json.gz')):
    index[h,i][a]=(z,e,ident)
EMPTY=bytes.fromhex('fffeff00')
offset={162:36,170:40,194:36}
C=Counter()
rows=[]
for h,c,rs in map(json.loads,sys.stdin):
    if mode=='net' and h in original:continue
    for i,n,v in rs:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=base64.b64decode(v,validate=True)
        J=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not J:continue
        try:
            tag=features_tag(b)
            assert 0x8000<tag<0xffff
        except (AssertionError,ValueError,IndexError,struct.error):
            tag=None

        @lru_cache(None)
        def right(z):
            if tag is None or z<0:return None
            try:
                t=next(candidates(b[z:z+32768],tag),None)
                if not t or t[0]!=0:return None
                _,w,i0,_=t
                B,_=body(b,z+w,len(b),c)
                if B:return z+w,B[-2],i0
            except (AssertionError,UnicodeError,struct.error,IndexError,ValueError):
                return None

        if mode=='net' and tag is not None:
            key=struct.pack('<H',tag)+bytes.fromhex('fffeff')
            for t in re.finditer(re.escape(key),b):
                z=t.start()
                for w in offset:
                    if z>=w+4 and b[z-w-4:z-w]==EMPTY:
                        J.append((c,z-w,z,len(b)))
        for cc,a,z,n in J:
            assert cc==c and n==len(b)
            C['windows']+=1
            if z-a not in offset:continue
            C['threeWidths']+=1
            if b[a-4:a]!=EMPTY:continue
            right0=right(z)
            if not right0 or (mode=='original' and right0!=index[h,i].get(z)):continue
            C['bothFlanks']+=1
            p=z-offset[z-a]
            t=struct.unpack_from('<H',b,p)[0]
            if not(0x8000<=t<0xffff and b[p+2:z-14]==bytes(z-16-p)
                   and 0x8000<=struct.unpack_from('<H',b,z-2)[0]<0xffff):
                continue
            C['framedSlot']+=1
            x=struct.unpack_from('<d',b,z-14)[0]
            if x==0:
                C['literalZero']+=1;continue
            if not(1e-12<=x<=1 and b[z-6:z-2]==bytes(4)):
                C['nonzeroShapeRefused']+=1;continue
            C['positive']+=1
            shifts=[j for j in (-4,-2,2,4) if b[a+j-4:a+j]==EMPTY or right(z+j)]
            if shifts:
                C['shiftedFlankRefused']+=1;continue
            if mode=='original':
                assert all(z-6<=x or y<=z-14 for x,y in known[h[:8],i])
            C['uniquePositive']+=1
            C['matchesLiteral1eMinus5']+=x==1e-5
            rows.append(dict(h=h,i=i,c=c,cfg=int(m[1]),a=a,z=z,digest=sha256(b).hexdigest()))
if mode=='original':assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda q:(q['h'],q['i'],q['a']))),separators=(',',':')))
