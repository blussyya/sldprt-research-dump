import base64
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

S=Path(sys.argv[1])
mode=sys.argv[2]
src=(S/'EXP1217/check_font_gap_packets.py').read_text()
ctx={'re':re,'struct':struct}
exec(compile(src[src.index('REL='):src.index('\ndef main(')],str(S/'EXP1217/check_font_gap_packets.py'),'exec'),ctx)
fonts,pair=ctx['fonts'],ctx['pair']
sys.path.insert(0,str(S/'EXP191'))
from manager import string
K={(120,60),(132,60),(136,64)}
relative=dict(K)
scope=defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads((S/'EXP2099/scope.json').read_bytes())['rows']:
    assert (l,r,k)==('style.fontData','fontGapPacket.firstModeUnknown','Config-N')
    scope[h,i].append((a,z,c,n))
assert sum(len(v)for v in scope.values())==1422
widths={z-a for v in scope.values()for a,z,_,_ in v}
assert sum(z-a for v in scope.values()for a,z,_,_ in v)==52074
C=Counter();out=[];seen=set()
for h,c,streams in map(json.loads,sys.stdin):
    assert h not in seen;seen.add(h)
    for i,n,data in streams:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):
            continue
        b=base64.b64decode(data,validate=True)
        F=list(fonts(b,c))
        spans={(a,z-12):(p,z)for (p,a,*_), (z,q,*_)in zip(F,F[1:]) if z-12-a in widths and pair(b,z-12,z) is not None}
        W=scope.pop((h,i),[]) if mode=='original' else [(a,z,c,len(b))for a,z in spans]
        for a,z,cc,size in W:
            assert (a,z)in spans and cc==c and size==len(b)
            w=z-a
            C['scope']+=1
            # Choose the width-specific location without inspecting its bytes.
            expected=relative.get(w)
            found=[]
            for m in re.finditer(rb'\xff\xfe\xff\x01',b[a:z]):
                p=a+m.start()
                if p+6>z:continue
                try:q,s=string(b,p)
                except (AssertionError,IndexError,UnicodeError,struct.error):continue
                if q==p+6 and len(s)==1 and s.isprintable():
                    found.append(p-a)
            if expected is None:
                C['otherWidth']+=1
                C['otherWidthOneUnitStrings']+=len(found)
                continue
            C['configuredWidth'+str(w)]+=1
            if found!=[expected]:
                C['widthCounterexample'+str(w)]+=1
                continue
            p=a+expected
            q,s=string(b,p)
            assert q==p+6 and len(s)==1 and s.isprintable() and b[p:p+4]==bytes.fromhex('fffeff01')
            sh=[b[p+j:p+j+3]==bytes.fromhex('fffeff') for j in (-4,-2,2,4)]
            assert not any(sh)
            C['matchedWidth'+str(w)]+=1
            out.append([h,i,c,a,z,p,q,hashlib.sha256(b).hexdigest()])
if mode=='original':assert not scope
print(json.dumps(dict(mode=mode,counts=C,rows=sorted(out)),sort_keys=True,separators=(',',':')))
