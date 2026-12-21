from base64 import b64decode
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
import json,sys

s=Path(sys.argv[1])
sys.path[:0]=[str(s/'EXP225'),str(s/'EXP170')]
from placements import planes
from names import candidates,features_tag

g=defaultdict(list); C=Counter(); A=[]
for t in json.load(open(sys.argv[2]))['rows']:g[t[0],t[1]].append(t)
for row in sys.stdin:
    h,i,l,raw=json.loads(row);scopes=g.pop((h,i));b=b64decode(raw);k=[]
    if l is not None:
        try:k=list(planes(dict(data=b64decode(l)),scopes[0][2]).items())
        except (ValueError,AssertionError,IndexError,UnicodeError):C['lwRefused']+=1
    try:ft=features_tag(b); names={a:ident for a,end,ident,n in candidates(b,ft)}
    except (ValueError,AssertionError,IndexError,UnicodeError):names={}
    for q in scopes:
        _,_,c,cfg,a,z,p,rf,lf,ty=q; assert sha256(b).hexdigest()==rf
        C['checked']+=1; C['lwAdmitted']+=bool(k); C['nextName']+=z in names
        vals=[unpack_from('<3d',b,p+i)for i in (0,24)]
        def hit(o,n,st=0):
            return [j for j in (-1,1) if b[p+st:p+24+st]==pack('<3d',*o) and b[p+24+st:p+48+st]==pack('<3d',*(t*j for t in n))]
        pos=[[j,sgn] for j,(o,n,*_)in k for sgn in hit(o,n)]
        control=sum(bool(hit(o,n,s))for j,(o,n,*_)in k for s in (-4,-2,2,4))
        A.append([h,i,a,z,cfg,p,names.get(z),pos,control,sha256(b64decode(l)).hexdigest() if l is not None else None])
        C['sameLW']+=bool(pos)
        C['shiftLW']+=control
assert not g
print(json.dumps(dict(counts=C,rows=sorted(A)),sort_keys=True,separators=(',',':')))
