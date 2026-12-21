import base64
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import re
import struct
import sys

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP1197'))
from read_drafting_unit_labels import ANCHOR,REL,ENV,atom,first_font,parse
mode=sys.argv[2]
scope=None
if mode=='original':
    scope={(h,i,a,z):(c,sz)for h,i,c,a,z,l,r,sz,k in json.load(open(sys.argv[3]))['rows']}
    assert len(scope)==219 and sum(z-a for h,i,a,z in scope)==44464
else:
    assert mode=='net'
    expected={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
    assert len(expected)==1000
    assert not expected.intersection(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
seenInputs=set()

def matching_tail(b,a,z,shift=0,countfix=0):
    p=a+204+shift
    if not a<=p<p+2<z:return None
    n=struct.unpack_from('<H',b,p)[0]+countfix
    if n!=5+countfix:return None
    e=p+2
    rs=[];txt=[]
    for _ in range(n):
        v=atom(b,e,z)
        if v is None:return None
        u,t=v;rs.append([e,u]);txt.append(t);e=u
    if e!=z:return None
    return p,rs,txt

C=Counter();out=[];seen=set()
for l in sys.stdin:
 h,c,rows=json.loads(l)
 if mode=='net':
    assert h in expected and h not in seenInputs
    seenInputs.add(h)
 for i,name,v in rows:
    m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',name,re.I)
    if not m:continue
    if scope is not None and not any(k[:2]==(h,i)for k in scope):
        continue
    b=base64.b64decode(v,validate=True)
    if b.count(REL)!=1 or b.count(ENV)!=1:continue
    lo=b.index(REL)+len(REL);hi=b.index(ENV)
    if hi<=lo:continue
    z=first_font(b,lo,hi)
    if z is None:continue
    scopes=[(s.start(),q)for s in re.compile(re.escape(ANCHOR)).finditer(b,lo,z)if (q:=parse(b,lo,z,s.start())) is not None]
    if len(scopes)!=1:continue
    p,(a,n,forms,old)=scopes[0]
    if scope is not None:
       k=(h,i,a,z)
       if k not in scope:continue
       assert scope.pop(k)==(c,len(b))
    C['checkedGaps']+=1
    target=matching_tail(b,a,z)
    if target is None:continue
    at,rs,txt=target
    results=[matching_tail(b,a,z,shift=d) is not None for d in (-4,-2,2,4)]
    wrong=[matching_tail(b,a,z,countfix=d) is not None for d in (-2,-1,1,2)]
    assert not any(results+wrong)
    # Confirm the right font is not one of this five-string run itself.
    f=atom(b,z,hi)
    assert f is not None
    C['exactLists']+=1
    C['provedBytes']+=z-at
    C['rightFontNameAlsoInList']+=f[1]in txt
    out.append(dict(h=h,i=i,c=c,cfg=int(m[1]),digest=sha256(b).hexdigest(),a=a,z=z,
                    countedFontSpan=[z,f[0]],countAt=at,count=5,strings=rs,
                    orderHash=sha256(b[at+2:z]).hexdigest(),countShifts=results,countChanges=wrong))
    seen.add(h)
assert scope is None or not scope
if mode=='net':assert seenInputs==expected
print(json.dumps(dict(counts=C,uniqueFiles=len(seen),versions=sorted(Counter(r['c']for r in out).items()),
   sequenceCopies=sorted(Counter(r['orderHash']for r in out).values()),rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),
   sort_keys=True,separators=(',',':')))
