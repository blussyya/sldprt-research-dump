import base64
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import re
import struct
import sys

S=Path(sys.argv[1]).resolve(); mode=sys.argv[2]
assert mode in ('original','net')
L=S/'EXP1217/check_font_gap_packets.py'
bb=L.read_text()
exec(compile(bb[bb.index('REL='):bb.index('\ndef main(')],str(L),'exec'))

G=json.load(open(S/'EXP2046/scope.json'))['rows']
W=defaultdict(list)
for x in G:W[x[0],x[1]].append(x)
widths={q[4]-q[3]for q in G}
named=json.load(lzma.open(S/'EXP1217/original-font-gap-packets.json.xz'))['rows']
ref=defaultdict(list)
for r in named:
    ref[r['file'],r['stream']].append(r)
oldFiles=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
netFiles={r['h']for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert not oldFiles&netFiles and len(netFiles)==1000
C=Counter();by=Counter();res=[];seen=set();sources=set()
def controls(b,a,z,kind,p):
    if kind=='fixed':
        return [q for q in (-4,-2,2,4)if 0<=p+q and p+q+17<=len(b) and b[p+q:p+q+17]==FLAG]
    return [q for q in (-4,-2,2,4)if 0<=p+q and p+q+12<=len(b) and pair(b,p+q,len(b)) is not None]

for line in sys.stdin:
    h,c,data=json.loads(line)
    assert h not in seen
    seen.add(h)
    assert (h in netFiles) if mode=='net' else (h in oldFiles)
    for i,n,raw in data:
        if not re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I):continue
        b=base64.b64decode(raw,validate=True)
        F=fonts(b,c)
        if not F:continue
        G={(u[1],v[0]):(u,v)for u,v in zip(F,F[1:]) if u[1]<v[0]}
        if mode=='original':
            X=[(r[3],r[4])for r in W.pop((h,i),[])]
        else:X=[(a,z)for a,z in G if z-a in widths]
        if not X:continue
        hard=[]
        for r in ref[h,i]:
           assert int(r['code'])==c
           if (r['left'],r['right']) not in G:continue
           for a,z,t,*d in r['uses']:
               if t in ('fixedPacket17','fixedPacket19'):
                   assert b[z-17:z]==FLAG
                   hard.append([z-17,z,'fixed'])
               elif t=='twoWordScalarPairs':
                   assert pair(b,a,z)==tuple(d[:2])
                   hard.append([a,z,'pair'])
        # Net standalone packets use the same full-fenced grammar, independently of any atlas tags.
        if mode=='net':
           for (a,z),(u,v) in G.items():
               if z-a in (17,19) and b[a:z] in (FLAG,bytes(2)+FLAG):hard.append([z-17,z,'fixed'])
               if z-a==12 and pair(b,a,z) is not None:hard.append([a,z,'pair'])
        for a,z in X:
            assert (a,z) in G
            C['gaps']+=1
            C['gapBytes']+=z-a
            fields=[]
            if z-a>17 and b[z-17:z]==FLAG:fields.append(('fixed',z-17,z))
            # Require a separately typed font tail to end at the packet; do not nominate internal matches.
            if z-a>12 and pair(b,a,z) is not None:fields.append(('pair',a,a+12))
            for k,x,y in fields:
               p=b[x:y]
               hits=[t[:2] for t in hard if t[2]==k and t[:2]!=[x,y] and b[t[0]:t[1]]==p]
               cond=controls(b,a,z,k,x)
               if k=='fixed':g=[x-a,z-y]
               else:g=[x-a,z-y,*pair(b,x,y)]
               C[k+'Candidates']+=1
               C[k+'NamedSameStream']+=bool(hits)
               C[k+'ShiftedStrict']+=len(cond)
               by[k,c,z-a]+=1
               res.append(dict(h=h,c=c,i=i,cfg=int(n.split('-')[-1]),a=a,z=z,kind=k,range=[x,y],
                               roles=g,streamDigest=sha256(b).hexdigest(),priorSameScope=hits,shifts=cond))
               sources.add(h)
assert mode=='net' or not W
if mode=='net':
    assert seen==netFiles
print(json.dumps(dict(counts=C,versions=[[*k,v]for k,v in sorted(by.items())],
  distinctSourceParts=len(sources),rows=sorted(res,key=lambda q:(q['h'],q['i'],q['a'],q['kind']))),
  sort_keys=True,separators=(',',':')))
