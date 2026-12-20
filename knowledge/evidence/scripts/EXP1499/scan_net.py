"""Check the original tolerance-list framing in independent CnfgObjs streams."""
import base64
from collections import Counter
import json
import re
import sys

from records import rows,TAG,U

P=bytes.fromhex('ffff01001400')+b'moPartConfigObject_c'
Z=bytes.fromhex('0180')
counts=Counter()
kept=[]
for line in sys.stdin:
    raw=json.loads(line)
    if raw[0]is None:
        counts.update(raw[1])
        continue
    h,i,blob=raw
    b=base64.b64decode(blob,validate=True)
    for m in re.finditer(re.escape(TAG),b):
        counts['literalDeclarations']+=1
        a=m.start()-30
        if a<2 or b[a:a+28]!=bytes(28):continue
        n=U.unpack_from(b,a+28)[0]
        if not n or n>256:continue
        counts['literalLead']+=1
        if not b.startswith(P,2):continue
        for k in range(m.end()+30,min(len(b)-1,a+30+n*512)):
            if not (b.startswith(P,k)or b.startswith(Z,k)):continue
            r=rows(b,a,k)
            if r is not None:
                spans,stop,tag=r
                kept.append([h,i,a,k,n,stop,tag])
counts['guardedGroups']=len(kept)
print(json.dumps({'counts':dict(counts),'groups':sorted(kept)},separators=(',',':'),sort_keys=True))
