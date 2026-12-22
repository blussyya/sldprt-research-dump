"""Compare complete guarded font payloads without reporting font names or words."""
from base64 import b64decode
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

s,rank,mode = Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
f=s/'EXP1217/check_font_gap_packets.py'
src=f.read_text()
ctx={'re':re,'struct':struct}
exec(compile(src[src.index('REL='):src.index('\ndef pair(')],str(f),'exec'),ctx)
fonts=ctx['fonts']
mode_pair=struct.Struct("<HfHf")
R=json.loads(rank.read_bytes())['rows']
K=('style.fontData','fontGapPacket.firstModeUnknown')
A=[(h[:8],i,c,a,z,n) for h,i,c,a,z,l,r,n,role in R if role=='Config-N' and (l,r)==K]
assert len(A)==1422 and sum(z-a for _,_,_,a,z,_ in A)==52074
scopes=defaultdict(set)
for h,i,c,a,z,n in A:
    scopes[h,i].add((c,a,z,n))
widths={z-a for _,_,_,a,z,_ in A}
counts=Counter()
bycode=Counter()
for line in sys.stdin:
    h,c,rows=json.loads(line)
    decoded={i:b64decode(x) for i,n,x in rows if re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I)}
    known={}
    for i,b in decoded.items():
        known[i]=list(fonts(b,c))
    own={}
    for i,F in known.items():
        b=decoded[i]
        own[i]=defaultdict(set)
        for p,z,*_ in F:
            q=p+4+2*b[p+3]
            own[i][b[q:z]].add(p)
    all_payloads=set().union(*(set(x) for x in own.values()))
    for i,F in known.items():
        b=decoded[i]
        spans={}
        for x,y in zip(F,F[1:]):
            a,z=x[1],y[0]-12
            if z<=a:
                continue
            f,u,g,v=mode_pair.unpack_from(b,z)
            if f<=2 and g<=2 and u==v==-1:
                spans[a,z]=(x[0],y[0])
        scope=scopes.pop((h[:8],i),set()) if mode=='original' else {
            (c,a,z,len(b)) for a,z in spans if z-a in widths}
        for cc,a,z,n in sorted(scope):
            assert cc==c and n==len(b) and (a,z) in spans
            counts['windows']+=1
            counts['bytes']+=z-a
            bycode[c,z-a]+=1
            w=68 if c>=17000 else 64
            if z-a<w:
                counts['tooShort']+=1
                continue
            counts['eligible']+=1
            local=own[i]
            sib=set().union(*(set(v) for j,v in own.items() if j!=i))
            counts['siblingComparator']+=bool(sib)
            p0,p1=spans[a,z]
            for p in range(a,z-w+1):
                x=b[p:p+w]
                counts['offsets']+=1
                if x not in all_payloads:
                    continue
                counts['exactFullPayload']+=1
                counts['matchesOwnFlank']+=bool(local.get(x,set())&{p0,p1})
                counts['matchesOwnNonFlank']+=bool(local.get(x,set())-{p0,p1})
                counts['matchesSibling']+=x in sib
                counts['shiftedFullHits']+=sum(b[p+j:p+j+w] in all_payloads for j in (-4,-2,2,4)
                                               if a<=p+j<=z-w)
            # Match each adjacent typed payload to itself outside the measured gap.
            for p in (p0,p1):
                q=p+4+2*b[p+3]
                counts['typedPositiveControls']+=b[q:q+w] in local
                counts['typedShiftedControls']+=sum(b[q+j:q+j+w] in all_payloads for j in (-4,-2,2,4))
if mode=='original':
    assert not scopes
print(json.dumps(dict(mode=mode,counts=dict(counts),byCodeAndWidth=[[*k,v] for k,v in sorted(bycode.items())]),
                 sort_keys=True,separators=(',',':')))
