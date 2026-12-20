"""Compare a counted row's four doubles with the separate checked RGB words."""
import base64
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(S/'EXP317'),str(S/'EXP327')]
from component_appearance import appearance
from repeated_appearances import CLASS, prefix as app_prefix
from component_property_rows import COMPONENT, CURVATURE, ROW, prefix

targets={(h,i,z) for h,i,z in json.loads(Path(sys.argv[2]).read_text())}
counts=Counter()
cases=[]
for line in sys.stdin:
    h,c,rs=json.loads(line)
    for i,name,data in rs:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',name,re.I):
            continue
        b=base64.b64decode(data)
        p=b.find(COMPONENT)
        if p<0:
            continue
        start=p+len(COMPONENT)
        end=b.find(CURVATURE,start)
        if end<0 or b[start:start+3]!=b'\x02\x00\x00':
            continue
        n=struct.unpack_from('<I',b,start+3)[0]
        if n<2 or n>1024:
            continue
        rows=[]
        for hit in re.finditer(ROW,b[start+7:end]):
            v=prefix(b,hit.start()+start+7,end)
            if v:
                rows.append(v)
        if len(rows)!=n or rows[0][0]!=start+7:
            continue
        literals=[]
        for m in re.finditer(re.escape(CLASS),b):
            u=m.end()
            v=app_prefix(b,u+12)
            if v and (app:=appearance(b,v[-1],len(b))):
                literals.append((u,*v,app[0][-1]))
        for row,nxt in zip(rows,rows[1:]):
            z=nxt[0]
            if (h,i,z) not in targets:
                continue
            targets.remove((h,i,z))
            rgb=struct.unpack_from('<I',b,row[1])[0]&0xffffff
            v=struct.unpack_from('<4d',b,row[4])
            ar=appearance(b,row[5],z)
            packed=None if not ar else struct.unpack_from('<I',b,ar[0][3]+1)[0]
            colors=[rgb]+([] if packed is None else [packed])
            direct=[]
            for k,col in enumerate(colors):
                if col>0xffffff:
                    continue
                a=[(col>>o)&255 for o in (0,8,16)]
                for order in (a,a[::-1]):
                    if v[1:]==tuple(x/255 for x in order):
                        direct.append(k)
            exact=[q for q,k,_,fa,stop,_ in literals if k&0xffffff==rgb and b[fa:stop]==b[row[4]:row[5]]]
            shift=[sum(k&0xffffff==rgb and b[fa+d:stop+d]==b[row[4]:row[5]] for q,k,_,fa,stop,_ in literals) for d in (-4,-2,2,4)]
            prefix_exact=[q for q,k,_,fa,stop,_ in literals if b[q:stop]==b[row[1]:row[5]]]
            full_exact=[q for q,k,_,fa,stop,e in literals if ar and e-q==ar[0][-1]-row[1]
                        and b[q:e]==b[row[1]:ar[0][-1]]]
            counts['prefixCopies']+=bool(prefix_exact)
            counts['appearanceBodyCopies']+=bool(full_exact)
            counts['differentTuple']+=len({v[1],v[2],v[3]})>1
            counts['differentTupleAndLiteralCopy']+=bool(exact) and len({v[1],v[2],v[3]})>1
            counts['nonGreyLiteralCopies']+=bool(exact) and len({rgb>>j&255 for j in (0,8,16)})>1
            counts['rows']+=1
            counts['completeAppearance']+=packed is not None
            counts['nonGrey']+=len({rgb>>j&255 for j in (0,8,16)})>1
            counts['directRGB']+=bool(direct)
            counts['literalTupleCopies']+=bool(exact)
            counts['literalShiftedCopies']+=sum(shift)
            counts['withLiteral']+=bool(literals)
            cases.append([h,c,i,z,len(literals),packed is not None,rgb==packed,bool(direct),exact,shift,prefix_exact,full_exact])
assert not targets
print(json.dumps(dict(counts=counts,cases=sorted(cases)),sort_keys=True,separators=(',',':')))
