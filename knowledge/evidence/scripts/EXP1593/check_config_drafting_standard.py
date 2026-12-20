"""Check the stored drafting-standard word against its bounded modified name."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1])
mode=sys.argv[2]
W=defaultdict(list)
if mode=='original':
    for h,c,i,a,z in json.load(open(sys.argv[3]))['rows']:W[h[:8],i].append((c,a,z))
else:
    prior=json.load(lzma.open(S/'EXP1197/net-drafting-unit-labels.json.xz'))
    for h,i,c,m,s,*_ in prior['rows']:
        W[h,i].append((c,m+2,s-12))
V=b'\xff\xfe\xff'
HEAD=bytes.fromhex('0000fffeff00000000000000000001000000ffffffff')
MOD=bytes.fromhex('ffff01000a00')+b'moRelMgr_c'
BASE=dict(ANSI=0,ISO=1,DIN=2,JIS=3,BSI=4,BS=4,GOST=5,GB=6)
regex=re.compile(r'(ANSI|ISO|DIN|JIS|BSI|BS|GOST|GB)-(MODIFIED|MODIFIZIERT|MODIFIÉ|修改)$',re.I)
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
counts=Counter()
rows=[]
top=Counter()
def parse(b,a,z,c):
    if not b.startswith(HEAD,a):return
    candidates=[]
    for j in (28,30,38):
        p=a+j
        if not b.startswith(V,p):continue
        n=b[p+3]
        e=p+4+2*n
        if e+16>z:continue
        word=U(b,p-4)
        if word>7:continue
        try:label=b[p+4:e].decode('utf-16le')
        except UnicodeError:continue
        if label and not label.isprintable():continue
        candidates.append((p,e,word,label))
    if len(candidates)==1:return candidates[0]
for line in sys.stdin:
    h,c,rr=json.loads(line)
    for i,n,text in rr:
        if (h[:8],i)not in W:continue
        vv=W.pop((h[:8],i))
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        assert m
        b=base64.b64decode(text)
        for cc,a,z in vv:
            assert cc==c
            counts['boundedRows']+=1
            r=parse(b,a,z,c)
            if r is None:
                counts['noUniquePrefix']+=1
                continue
            p,e,word,label=r
            counts['parsed']+=1
            matched=regex.fullmatch(label)
            matched_name=matched[1].upper()if matched else None
            comparison=matched_name in BASE and word==BASE[matched_name]
            if matched_name:top[matched_name,word]+=1
            counts['namedStandardCandidate']+=bool(matched)
            counts['ownLabelMatches']+=comparison
            counts['emptyName']+=not label
            counts['otherCustomName']+=bool(label and not matched)
            sh=[d for d in (-4,-2,2,4)if b.startswith(V,p+d) and U(b,p+d-4)==word]
            assert not sh or not comparison
            control={k:U(b,p+k) for k in (-8,-6,-2)if p+k>=a}
            other=[k for k,v in control.items()if matched_name and v==BASE[matched_name]]
            if comparison:counts['shiftedWordOnly']+=len(other)
            rows.append(dict(h=h,i=i,c=c,cfg=int(m[1]),a=a,z=z,start=p,end=e,value=word,kind=matched_name,
                             category='documented' if matched_name else 'custom'if label else 'empty',
                             locale={'MODIFIED':'English','MODIFIZIERT':'German','MODIFIÉ':'French','修改':'Chinese'}[matched[2].upper()] if matched else None,
                             hit=comparison,shifted=sh,digest=hashlib.sha256(b).hexdigest(),wordOnlyShifts=other))
print(json.dumps(dict(counts=counts,absent=len(W),names=[[*k,v]for k,v in sorted(top.items())],
                      rows=sorted(rows,key=lambda r:(r['h'],r['i'],r['start']))),sort_keys=True,separators=(',',':')))
