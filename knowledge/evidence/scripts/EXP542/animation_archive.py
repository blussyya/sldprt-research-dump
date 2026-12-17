"""EXP-542. Close bounded animation archive variants without storing text."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,191,340)]
from arrays import inputs,u16,u32
from manager import string
from expanded_face_arrays import expansion

MANAGER=b'\xff\xff\x01\x00\x14\x00moAnimationManager_c'
KEY=b'\xff\xff\x01\x00\x0f\x00moAnimKeyData_c'
WIDE=b'\xff\xfe\xff'
GUID=re.compile(r'\{[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}')
E=(AssertionError, UnicodeError, IndexError, ValueError, struct.error)


def bounded(b,start,has_guid,name):
    limits=[(i,n) for i in (16,20,24,36) for n in (2,6)
            if b[start+i:start+i+8]==struct.pack('<iI',-1,n)]
    for off,form in limits:
        s=start+off
        if form==6:
            assert off==(24 if has_guid else 16)
            assert b[start:s]==bytes(off)
            assert struct.unpack_from('<d',b,s+34)[0]==-1.0
            tail=struct.unpack_from('<d',b,s+42)[0]
            assert math.isfinite(tail)
            assert u32(b,s+83)==4
            widths=(123,127,131,135) if has_guid else (111,115)
            for w in widths:
                p=start+w
                if u16(b,p-2)==1 and b.startswith(WIDE,p):
                    z,text=string(b,p)
                    if z==len(b) and text==name:
                        return (form,s,p,w,tail==-1.0)
        if form==2 and not has_guid:
            if off==36 and len(b)-start==46:
                assert struct.unpack_from('<d',b,start+8)[0]==1000.
                return (form,s,None,46,None)
            if off==20:
                assert struct.unpack_from('<d',b,start)[0]==1000.
                assert b[start+54:start+58]==b'\xff'*4
                w=len(b)-start
                if w in (66,80):
                    return (form,s,None,w,None)
                p=start+80
                if p+4<=len(b) and u16(b,p-2)==1 and b.startswith(WIDE,p):
                    z,text=string(b,p)
                    if z==len(b) and text==name:
                        return (form,s,p,80,None)
    return None


def read(b):
    if not (b.startswith(MANAGER,4) and b[30:38]==struct.pack('<iI',-1,1)
            and b.startswith(KEY,38) and b.startswith(WIDE,59)):
        return None
    p,name=string(b,59)
    assert name and all(x.isprintable() for x in name)
    strings=[[59,p,'studyName']]
    has_guid=False
    if b.startswith(WIDE,p):
        q,v=string(b,p)
        assert GUID.fullmatch(v)
        strings.append([p,q,'guidString'])
        p=q
        assert b.startswith(WIDE,p)
        q,v=string(b,p)
        assert not v
        strings.append([p,q,'emptyCString'])
        p=q
        has_guid=True
    try:
        result=bounded(b,p,has_guid,name)
    except E:
        result=None
    return strings,p,result


def report(root,maps,reader):
    totals=defaultdict(Counter)
    widths=Counter()
    rows=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            kind=s['type']
            if kind not in ('Animator','Animator__ZLB','Animator__Zip'):
                continue
            i=s['id']
            k=totals[kind]
            if kind=='Animator__Zip':
                k['unexpandedZipInputs']+=1
                continue
            pieces=[(j,expansion(s,p,reader)) for j,p in enumerate(s['parts'])] if kind.endswith('__ZLB') else [(None,s['data'])]
            for j,b in pieces:
                k['sections']+=1
                try:
                    v=read(b)
                except E:
                    v=None
                if v is None:
                    k['headerRejected']+=1
                    continue
                st,start,result=v
                k['headersRead']+=1
                version=u32(b,0)
                k['versionAgreesWithFile']+=version==c
                if result:
                    form,p,end,width,last_scalar=result
                    k['completeBoundaries']+=1
                    k['form'+str(form)]+=1
                    k['duplicateNameCloses']+=end is not None
                    k['bodyF64After42MinusOne']+=last_scalar is True
                    k['shiftedHeaderSentinelMatches']+=b[p+2:p+10]==struct.pack('<iI',-1,form)
                    widths[kind,len(st),form,width]+=1
                else:
                    k['unclosedPayload']+=1
                rows.append([d,i,j,c,kind,len(b),version,st,start,result])
    rows.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    return dict(counts=totals,forms=[[*k,n] for k,n in sorted(widths.items())],rows=rows)


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
