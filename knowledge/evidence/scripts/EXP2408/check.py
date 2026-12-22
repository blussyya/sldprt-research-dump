from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json
import lzma
import re
import sys

S,R=map(Path,sys.argv[1:3])
mode=sys.argv[3]
rk=R.read_bytes()
L,T='copiedNamingLink.savedSecond','topologyComponent.innerTag'
read=lambda p:json.loads(p.read_bytes())
digest=sha256(rk).hexdigest()
assert digest==read(S/'EXP2402/ledger.json')['rankSHA256']
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(rk)['rows']:
    if (l,r,k)==(L,T,'Config-N-ResolvedFeatures'):
        W[h,i].append((c,a,z,n))
assert sum(len(g) for g in W.values())==426
if mode=='scope':
    print(json.dumps({'rows':sorted(W)},separators=(',',':')))
    sys.exit()

sys.path[:0]=[str(S/f'EXP{x}') for x in (266,567,268)]
from short_reference_prefixes import KEY,body_width,component,short,u16
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming

original=mode=='original'
assert mode in ('original','net')
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
typed=defaultdict(dict)
if original:
    for d,i,c,_,v,_,_,q,_,_,_,tag,role in json.load(lzma.open(S/'EXP266/ranges.json.xz')):
        typed[d[:8],i][v]=(q,tag,role)
offsets={138:28,184:28,370:218}
shifts=(-4,-2,2,4)
counts=Counter(); rows=[]
for h,c,ss in map(json.loads,sys.stdin):
    if not original and h in old:
        continue
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=b64decode(data,validate=True)
        w=body_width(c)

        def key(a):
            k=naming(b,a) if a>=0 else None
            if k and 0<k[1]<32767 and 0<k[2]<65536 and 700000000<=k[3]<=2200000000:
                return k

        def right(z):
            q=z+w+5
            if z<2 or q+54>len(b) or not short(u16(b,z-2)):
                return
            if not prefix(b,q) or component(b,q,w)!=z+2:
                return
            x,y=unpack_from('<2I',b,z+9)
            if 0<x<65536 and x==y and (k:=key(q+38)):
                return q,k

        if original:
            group=W.pop((h,i),[])
        else:
            group=[]
            for f in re.finditer(re.escape(KEY),b):
                z=f.start()-20-w-5
                r=right(z)
                if not r:
                    continue
                options=[z-width for width in offsets if key(z-width-16)
                         and key(z-width-16)[1]==r[1][1]]
                counts['netAmbiguousStarts']+=len(options)>1
                group.extend((c,a,z,len(b)) for a in options if len(options)==1)

        for code,a,z,nexp in group:
            assert c==code and len(b)==nexp
            counts['rankOrGuardedWindows']+=1
            if z-a not in offsets:
                continue
            counts['widthWindows']+=1
            l=key(a-16); r=right(z)
            if not l or not r or l[1]!=r[1][1]:
                continue
            q,k=r
            counts['bothFlanks']+=1
            p=a+offsets[z-a]
            if not short(u16(b,p-4)) or b[p+w]!=0:
                continue
            template=b[z:z+2+w]
            starts=[f.start() for f in re.finditer(re.escape(template),b[a:z])]
            if starts!=[p-2-a]:
                counts['noUniqueAtCheckedStart']+=1
                continue
            moves=[[sum(b[p-2+j:p+w+j]==template for j in shifts),
                    sum(b[z+j:z+2+w+j]==template for j in shifts)],
                   [sum(b[p-2:p+w]==b[z+j:z+2+w+j] for j in shifts),
                    sum(b[p-2+j:p+w+j]==b[z:z+2+w] for j in shifts)]]
            assert not any(moves[0]+moves[1])
            declared=None
            if original:
                check=typed[h[:8],i][z+2]
                assert check[:2]==(q,u16(b,z))
                declared=check[2]
            counts['copied']+=1
            rows.append(dict(h=h,i=i,c=c,cfg=int(m[1]),n=n,a=a,z=z,p=p,q=q,w=w,
                             rawNameKeysAgree=l[2:]==k[2:],outerTagsAgree=b[p-4:p-2]==b[z-2:z],
                             sourceLiteralClass=declared,rfSHA256=sha256(b).hexdigest(),
                             checkedShifts=[4,4]))
if original:
    assert not W
print(json.dumps(dict(counts=counts,rankSHA256=digest,rows=sorted(rows,key=lambda x:(x['h'],x['i'],x['a']))),
                 sort_keys=True,separators=(',',':')))
