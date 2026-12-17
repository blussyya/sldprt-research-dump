"""EXP-580. Read external document records and copied hatch fields in CMgr."""
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (170,191,203,330)]
from external_document_spans import EXTERNAL, declaration, read, simple_name
from feature_nodes import inputs,xml
from manager import string

HATCH=declaration('gcXhatch_c')
EXTS=re.compile(re.escape(EXTERNAL))
PAT=re.compile(re.escape(HATCH))
LAYOUTS=(4400,7000,9000,11000,13000,14000)
ERROR=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)


def document(b,p):
    candidates={}
    for c in LAYOUTS:
        try:
            handles,values,start,inline,q,z,label=read(b,p,c)
        except ERROR:
            continue
        if len(values)!=2 or not values[0].lower().endswith('.sldprt'):
            continue
        if simple_name(values[0])!=simple_name(values[1]):
            continue
        candidates[start,q,z,tuple(tuple(r) for r in inline)]=(handles,values,start,inline,q,z,label)
    return next(iter(candidates.values())) if len(candidates)==1 else None


def hatch(b,p):
    if b[p:p+3]!=b'\xff\xfe\xff':
        return None
    try:
        q,t=string(b,p)
    except ERROR:
        return None
    if q+28>len(b) or t and not t.isprintable():
        return None
    args=struct.unpack_from('<3dI',b,q)
    x,scale,y,_=args
    if not (math.isfinite(x) and math.isfinite(scale) and math.isfinite(y) and abs(x)<=100 and 0<scale<10000):
        return None
    return q,t


def annotations(a,p,h,start,inline,q,z):
    rows=[[a,p,'documentClass']]
    for j,(at,body,end) in enumerate(h):
        rows.extend([[at,body,'documentStringObjectTag'],
                     [body,end,'pathString' if j==0 else 'documentNameString']])
    rows.extend([[start,start+1,'documentKindWordUnknown'],
                 [start+1,start+3,'documentZeroWord'],
                 [start+3,start+7,'documentSaveWordUnknown']])
    for a,z0 in inline:
        rows.append([a,z0,'inlineDocumentStringUnknown'])
    ended=inline[-1][-1] if inline else start+7
    rows.extend([[ended,q,'beforeConfigurationUnknown'],[q,z,'configurationString']])
    return rows


def main(root,maps,target):
    counts=Counter()
    codes=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        sha,c=f['sha'][:8],f['version']
        s0=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        configs=set()
        if s0:
            try:
                configs={x.get('Name') for x in xml(s0) if x.tag=='Configuration' and x.get('Name') is not None}
            except ERROR:
                pass
        docs=defaultdict(set)
        hatches=[]
        for s in f['streams']:
            b=s['data']
            if s['type'] in ('Config-N','Config-N-ResolvedFeatures'):
                for m in EXTS.finditer(b):
                    try:
                        _,vs,_,__,___,____,label=read(b,m.end(),c)
                    except ERROR:
                        continue
                    if len(vs)==2:
                        docs[tuple(vs)].add(label)
            if s['type']=='Config-N-LWDATA':
                a=b.find(HATCH)
                if a>=0 and (x:=hatch(b,a+len(HATCH))):
                    q,t=x
                    w=40 if c>=11000 else 28
                    hatches.append((t,b[q:q+w]))
        for s in f['streams']:
            if s['type']!='CMgr':
                continue
            i,b=s['id'],s['data']
            q0=codes[c]
            for m in EXTS.finditer(b):
                a,p=m.span()
                counts['documentDeclarations']+=1
                q0['documentDeclarations']+=1
                d=document(b,p)
                if not d:
                    continue
                h,vs,start,inline,q,z,label=d
                counts['closedDocuments']+=1
                q0['closedDocuments']+=1
                counts['documentConfigurationsInKeywords']+=label in configs
                counts['matchingPairInConfigOrFeatures']+=tuple(vs) in docs
                counts['matchingTripleInConfigOrFeatures']+=label in docs.get(tuple(vs),())
                counts['emptyDocumentConfigurations']+=not label
                for shift in (-2,2):
                    counts[f'documentAt{shift}']+=document(b,p+shift) is not None
                rows.append([sha,i,annotations(a,p,h,start,inline,q,z)])
            for m in PAT.finditer(b):
                a,p=m.span()
                counts['hatchDeclarations']+=1
                q0['hatchDeclarations']+=1
                x=hatch(b,p)
                if not x:
                    continue
                q,name=x
                if not hatches:
                    continue
                counts['hatchWithLWDATA']+=1
                counts['hatchSameName']+=any(name==t for t,_ in hatches)
                copy=[w for t,w in hatches if t==name and len(w)>=28 and b[q:q+28]==w[:28]]
                if not copy:
                    continue
                counts['hatchCommonPrefixAndNameExact']+=1
                q0['hatchMatchedCommon']+=1
                w0=max([28]+[len(w) for w in copy if b[q:q+len(w)]==w])
                counts['hatchReadBytes'+str(w0)]+=1
                for shift in (-2,2):
                    counts[f'hatchNumericAt{shift}']+=any(b[q+shift:q+28+shift]==w[:28] for w in copy)
                fields=[[a,p,'hatchClass'],[p,q,'hatchName'],
                        [q,q+8,'hatchFirstF64'],[q+8,q+16,'hatchSecondF64'],
                        [q+16,q+24,'hatchThirdF64Unknown'],[q+24,q+28,'hatchWordUnknown']]
                if w0>28:
                    fields.append([q+28,q+w0,'hatchExtraBytesUnknown'])
                rows.append([sha,i,fields])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=codes,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
