"""Read counted configuration lights through independently indexed feature nodes."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import struct
import sys

E=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(E/f'EXP{n}') for n in (170,183,191,203,240,340)]
from arrays import inputs,u16,u32
from display_lights import A,D,P,VIEW,list_rows
from feature_nodes import body,xml
from manager import string
from names import ENV,candidates,pair_tag

BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
WIDE=b'\xff\xfe\xff'
ONE=struct.pack('<d',1.)
SIXTEEN=struct.pack('<d',16.)
SHIFT=(-4,-2,2,4)
FOLDER_PREFIX={1:8,2:12,3:16}


def fields(b,p,stop,kind):
    if not 0<=p or p+48>stop or not b.startswith(WIDE,p+44):
        return
    check=struct.unpack_from('<3d',b,p)
    if not all(math.isfinite(v) and 0<=v<=1 for v in check):
        return
    try:
        x,n=string(b,p+44)
    except BAD:
        return
    width=36 if kind=='ambient' else 68
    if x+width>stop or not n or not n.isprintable():
        return
    if b[x+12:x+20]!=ONE or b[x+24:x+32]!=SIXTEEN or u32(b,x+20)>1:
        return
    if kind=='directional':
        angles=struct.unpack_from('<2d',b,x+36)
        if not all(math.isfinite(v) and abs(v)<=360 for v in angles):
            return
    return x,x+width,n


def tail(b,p,z,code):
    # The environment node's child list is followed by the 47-byte prefix used in EXP-759.
    s=p+47
    if s+60>z or not b.startswith(WIDE,s):
        return
    try:
        q,_=string(b,s)
    except BAD:
        return
    end=q+56
    if z-end not in range(8,40,2):
        return
    if b[q+42:q+46]!=b'\xff'*4 or u16(b,end-2)!=2:
        return
    return p,s,q,end


def named_nodes(b,index):
    try:
        tag=pair_tag(b)
        return {a:(z,i,n) for a,z,i,n in candidates(b,tag) if (i,n) in index}
    except BAD:
        return {}


def environment(b,index,c,count_offset=0,count_adjust=0):
    s=b.find(ENV)
    stop=b.find(VIEW,s)
    if s<0 or stop<0:
        return
    start=s+len(ENV)
    n=index.get(start)
    if not n:
        return
    sketch=n[0]
    delta=FOLDER_PREFIX[1 if c<6000 else 2 if c<10000 else 3]
    a=sketch+delta-2
    w=u16(b,a+count_offset)+count_adjust
    p=a+2
    if not b.startswith(A,p) or not 2<=w<=64:
        return
    rows=[]
    short=None
    for ordinal in range(w):
        kind='ambient' if ordinal==0 else 'directional'
        if ordinal<=1:
            C=A if ordinal==0 else D
            if not b.startswith(C,p):
                return
            obj=p+len(C)
        else:
            if p+2>stop:
                return
            tag=u16(b,p)
            if not 0x8000<tag<65535 or (short is not None and tag!=short):
                return
            short=tag
            obj=p+2
        if obj not in index:
            return
        read,_,name=index[obj]
        try:
            b0,_=body(b,read,stop,c)
        except BAD:
            return
        if not b0 or b0[-1]:
            return
        mark=b0[-2]
        choices=[]
        for d in (4,8,12,16):
            at=mark+d
            v=fields(b,at,stop,kind)
            if not v:
                continue
            q,z,nm=v
            if ordinal+1<w:
                if ordinal==0 and not b.startswith(D,z):
                    continue
                if ordinal and (z+2 not in index or not 0x8000<u16(b,z)<65535):
                    continue
            elif not tail(b,z,stop,c):
                continue
            choices.append((at,q,z,nm))
        if len(choices)!=1:
            return
        at,q,end,nm=choices[0]
        rows.append(dict(at=p,nodeAt=obj,markerEnd=mark,bodyAt=at,nameAt=at+44,nameEnd=q,end=end,
                         kind=kind,ordinal=ordinal,nodeName=name,displayName=nm))
        p=end
    return a,stop,rows


def display_sources(f,reader):
    out=defaultdict(list)
    for s in f['streams']:
        k=s['type']
        if k!='DisplayLists':
            continue
        layers=[(None,s['data'])]
        for layer,b in layers:
            try:
                rr,_=list_rows(b,b.index(A))
            except BAD:
                continue
            for at,p,q,z,stop,kind in rr:
                out[kind,b[p:q]].append((s['id'],layer,z,stop,b[z:stop]))
    return out


def fields_for_row(r,angle):
    a,x,z,p=(r[k] for k in ('bodyAt','nameAt','nameEnd','end'))
    F=[[a,a+24,'lightIntensityValues'],[a+24,a+28,'lightPackedColor'],
       [a+28,x,'lightPrefixWordsUnknown'],[x,z,'lightDisplayName'],
       [z,z+36,'lightBodyFieldsUnknown']]
    if r['kind']=='directional':
        F.extend([[z+36,z+52,'directionalValues' if angle else 'directionalValuesUnknown'],
                  [z+52,p,'directionalTailUnknown']])
    return F


def main(root,maps,reader,out):
    reports=[]
    count=defaultdict(Counter)
    seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        N={(int(e.get('id')),e.get('Name')) for e in xml(kw) if e.get('id') and e.get('Name')} if kw else set()
        if not N:
            continue
        choices=[]
        C=count[c]
        scope=defaultdict(list)
        for st in f['streams']:
            if st['type']!='Config-N' or ENV not in st['data']:
                continue
            b=st['data']
            C['environmentCandidates']+=1
            indexed=named_nodes(b,N)
            seq=environment(b,indexed,c)
            if not seq:
                C['unclosedEnvironment']+=1
                continue
            a,z,rows=seq
            C['closedLists']+=1
            for d in SHIFT:
                C[f'shiftCount:{d:+d}']+=bool(environment(b,indexed,c,count_offset=d))
            for d in (-1,1):
                C[f'countPlusMinusOne:{d:+d}']+=bool(environment(b,indexed,c,count_adjust=d))
            choices.append((st,a,z,rows))
            for r in rows:
                n=indexed[r['nodeAt']]
                scope[r['kind'],n[1],n[2]].append((st['id'],b[r['bodyAt']:r['end']]))
        if not choices:
            continue
        display=display_sources(f,reader)
        for st,a,z,rows in choices:
            b=st['data']
            out_rows=[]
            for r0 in rows:
                r=dict(r0)
                p=r['bodyAt']
                x=r['nameEnd']
                d=r['end']
                key=r['kind'],b[p:x]
                alt=display[key]
                same=[(i,j,q,q+40) for i,j,q,y,raw in alt
                      if r['kind']=='directional' and q+56<=y and raw[40:56]==b[x+36:x+52]]
                C['children']+=1
                C[r['kind']]+=1
                C['sameNodeAndDisplayName']+=r['nodeName']==r['displayName']
                C['headerAndNameDisplayCopy']+=bool(alt)
                C['directionalCopyEligible']+=r['kind']=='directional' and bool(alt)
                C['directionalPairCopies']+=bool(same)
                C['directionalPairNonzero']+=bool(same) and b[x+36:x+52]!=bytes(16)
                r['displayCopies']=[[i,j,q]for i,j,q,_,_ in alt]
                r['angleCopies']=same
                owns=[group for (role,_,name),group in scope.items()
                      if role==r['kind'] and name==r['nodeName'] and any(i==st['id'] for i,_ in group)]
                ref = scopes_from_exact(owns,st['id'],b[p:d])
                r['siblingCompared'],r['siblingExact']=ref
                C['siblingComparable']+=bool(ref[0])
                C['siblingBodyExact']+=bool(ref[1])
                for off in SHIFT:
                    C[f'childBodyShift:{off:+d}']+=bool(fields(b,p+off,z,r['kind']))
                    if r['kind']=='directional':
                        C[f'directionalCopyShift:{off:+d}']+=any(
                           raw[40:56]==b[x+36+off:x+52+off] for _,_,_,_,raw in alt if len(raw)>=56)
                r['fields']=fields_for_row(r,bool(same))
                del r['nodeName'],r['displayName']
                out_rows.append(r)
            reports.append(dict(file=h,stream=st['id'],code=c,countAt=a,viewAt=z,rows=out_rows))
    totals={}
    for C in count.values():
        for k,n in C.items():
            totals[k]=totals.get(k,0)+n
    out.write_text(json.dumps(dict(counts=totals,byCode=count,
      rows=sorted(reports,key=lambda r:(r['file'],r['stream']))),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(totals,sort_keys=True))


def scopes_from_exact(groups,i,b):
    if len(groups)!=1:
        return 0,0
    scope=[x for j,x in groups[0] if i!=j]
    return len(scope),sum(x==b for x in scope)


if __name__=='__main__':
    root,maps,reader,out=map(Path,sys.argv[1:])
    main(root,maps,reader.resolve(),out)
