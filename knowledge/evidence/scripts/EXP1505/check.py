"""Verify local short property tables against counted owner labels and typed XML."""
from collections import Counter
from hashlib import sha256
import base64
import json
import lzma
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree as ET

S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path[:0]=[str(S/f'EXP{n}')for n in (585,191)]
from manager_property_lists import LIST,rows,wide,ole_text,ERRORS
from manager import headers,manager

O=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
W0=re.compile(rb'\xff\xfe\xff')
label='User Generated'
counts=Counter()
out=[]

def local(tag):
    return tag.rsplit('}',1)[-1]

def properties(raw,document=False):
    try:root=ET.fromstring(raw)
    except ET.ParseError:return {}
    P={}
    for x in root.iter():
        if local(x.tag)!='property':continue
        n=x.get('name')
        if not n:continue
        c={y.text or ''for y in x.iter()if local(y.tag)=='lpstr'}
        if n not in P:P[n]=set()
        P[n].update(c)
    return P

def document_label(name,config):
    suffix=':'+config+':'+label
    return name[:-len(suffix)]if name.endswith(suffix)and len(name)>len(suffix)else None

for line in sys.stdin:
    h,code,sources=json.loads(line)
    counts['candidateFiles']+=1
    data={name:(i,base64.b64decode(raw,validate=True))for i,name,raw in sources}
    I,b=next((v for k,v in data.items()if k.rsplit('/',1)[-1]=='CMgr'))
    if mode=='original':
        claim=[j for j,(k,_,_)in enumerate(O[h][4])if k=='CMgr']
        assert len(claim)==1
        I=claim[0]
    hd=next((v for k,v in data.items()if k.rsplit('/',1)[-1]=='CMgrHdr2'),None)
    if hd is None:continue
    try:
        m=sorted(manager(b))
        hr,_=headers(hd[1],code)
    except ERRORS:
        counts['refusedManagerHeader']+=1
        continue
    N={r[4]:r[6]for r in hr}
    if not m or any(N.get(r[3])!=r[4]for r in m):continue
    props={};doc={}
    for k,(_,v) in data.items():
        if a:=re.fullmatch(r'docProps/Config-(\d+)-Properties\.xml',k,re.I):
            props[int(a[1])]=properties(v)
        elif k.lower()=='docprops/custom.xml':
            doc=properties(v,True)
        elif k=='\x05DocumentSummaryInformation':
            for name,text in ole_text(v).items():doc.setdefault(name,set()).add(text)
    candidates=[]
    for k in W0.finditer(b):
        p=k.start()
        try:a,n=wide(b,p)
        except ERRORS:continue
        if not n.endswith(label)or a+6>len(b):continue
        group=next((j for j in reversed(range(len(m)))if m[j][0]<p),None)
        if group is None:continue
        cid,cname=m[group][3:5]
        support=document_label(n,cname)
        literal=LIST.match(b,a)
        if literal:
            if support is not None:
                candidates.append((p,a,literal.end(),cid,support,group,None))
            continue
        t=struct.unpack_from('<H',b,a)[0]
        if not 0x8000<t<0xffff:continue
        target=cid
        if support is None:
            if group!=len(m)-1 or not n.endswith('@'+label):continue
            support=n[:-len(label)-1]
            target=None
        if not support:continue
        candidates.append((p,a,a+2,target,support,group,t))
    literals=[x for x in candidates if x[-1]is None]
    if not literals:continue
    P=[]
    for p,a,q,cfg,d,g,t in candidates:
        if t is None or not any(d==l[4]and l[1]<a for l in literals):continue
        n=struct.unpack_from('<I',b,q)[0]
        if not n:continue
        endlimit=m[g+1][0]if g+1<len(m)else len(b)
        if not q<endlimit:continue
        try:fs,rr,z=rows(b,q+4,n)
        except ERRORS:
            counts['malformedRows']+=1
            continue
        if z>endlimit:
            counts['outsideOwner']+=1
            continue
        P.append((p,a,q,z,cfg,d,t,fs,rr))
    if len({r[6]for r in P})>1:
        counts['localTagAmbiguous']+=1
        continue
    for p,a,q,z,cfg,d,t,fs,rr in P:
        Q=props.get(cfg,{})if cfg is not None else doc
        Qs=[v for k,v in props.items()if k!=cfg]
        nam=sum(name in Q for name,*_ in rr)
        same=sum(v in Q.get(name,())or x in Q.get(name,())for name,_,v,x,_ in rr)
        rival=sum((v in Q.get(name,())or x in Q.get(name,()))and
                  any(name in a for a in Qs)and
                  not any(v in a.get(name,())or x in a.get(name,())for a in Qs)for name,_,v,x,_ in rr)
        controls=[]
        for sh in (-4,-2,2,4):
            try:_,_,end=rows(b,q+4+sh,len(rr))
            except ERRORS:continue
            if end==z:controls.append(['shift',sh])
        if len(rr)>1:
            for w in (8,16):
                try:_,_,end=rows(b,q+4,len(rr),w)
                except ERRORS:continue
                if end==z:controls.append(['stride',w])
        scope='namedConfig'if cfg is not None else 'document'
        counts['tables']+=1;counts['rows']+=len(rr);counts[scope+'Rows']+=len(rr)
        counts[scope+'Names']+=nam;counts[scope+'Values']+=same
        counts[scope+'SiblingRefusal']+=rival
        counts['shiftControls']+=len(controls)
        counts['exactPropertyScope']+=bool(Q)
        out.append(dict(h=h,code=code,stream=I,config=cfg,labelAt=p,at=a,countAt=q,end=z,tag=t,
                        rows=len(rr),nameHits=nam,valueHits=same,siblingRefusals=rival,negativeControls=controls,
                        fields=fs,shapeSHA256=sha256(b[a:z]).hexdigest()))
print(json.dumps(dict(counts=counts,rows=sorted(out,key=lambda r:(r['h'],r['at']))),sort_keys=True,separators=(',',':')))
