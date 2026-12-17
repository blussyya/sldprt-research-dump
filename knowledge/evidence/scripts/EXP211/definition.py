"""EXP-211. Read the Definition transform and the counted line tables."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (170,183,191,210):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,u16,u32
from header_logs import declare
from manager import string

ROOT=bytes.fromhex('303da383c527ce11bfd400400513bb57')
LINE=declare('moLineStyle_c')
MGR=declare('uiLineFontMgr_c')
ENV=declare('uiUserModelEnv_c')
FONT=declare('uiLFConfig_c')
BOM=declare('moBomInfoMgr_c')
JOURNAL=declare('uoJournal_c',0)
SCOPES={'DisplayLists','Config-N','Config-N-LWDATA','Config-N-ResolvedFeatures'}


def mark(out,p,z,label):
    assert 0<=p<z
    out.append([p,z,label])
    return z


def image_transform(b,code,out):
    base=0 if code==629 else 16 if code<=3400 else 20
    assert b.startswith(ROOT,base) and b.count(ROOT)==1
    p=mark(out,base,base+16,'archiveIdentifier')
    if code==629:
        assert b.startswith(declare('moPart_c'),p)
        return None,None,None
    assert b[p:p+3]==bytes(3)
    p=mark(out,p,p+3,'transformPrefixUnknown')
    flag=b[p]
    assert flag in (0,1)
    a=p+1
    p=mark(out,p,a,'rotationPresent')
    vals=None
    if flag:
        vals=struct.unpack_from('<9d',b,p)
        p=mark(out,p,p+72,'rotation3x3')
    axyz=p
    p=mark(out,p,p+24,'translation3')
    p=mark(out,p,p+8,'transformScale')
    return (a,axyz,p),vals,struct.unpack_from('<4d',b,axyz)


def line_table(b,a,m,out):
    n=u32(b,a-4)
    assert n>0 and n<=32
    p=mark(out,a-4,a,'lineStyleCount')
    p=mark(out,p,p+len(LINE),'classDeclaration')
    rows={}
    ref=None
    for i in range(n):
        q,key=string(b,p)
        p=mark(out,p,q,'styleKey')
        q,_=string(b,p)
        p=mark(out,p,q,'localizedStyleName')
        length=u16(b,p)
        assert 0<length<=32 and key not in rows
        p=mark(out,p,p+2,'linePatternCount')
        vals=struct.unpack_from(f'<{length}d',b,p)
        assert all(math.isfinite(x) for x in vals)
        rows[key]=vals
        p=mark(out,p,p+8*length,'linePatternValues')
        assert b[p]==int(i+1==n)
        p=mark(out,p,p+1,'lineEndFlag')
        if i+1<n:
            tag=u16(b,p)
            if ref is None:
                ref=tag
            assert 0x8000<=tag<0xffff and tag==ref
            p=mark(out,p,p+2,'classReference')
    assert p==m
    return rows


def font_table(b,a,code,out):
    p=mark(out,a,a+len(MGR),'classDeclaration')
    n=u16(b,p)
    assert 0<n<=64
    p=mark(out,p,p+2,'lineFontCount')
    width=2 if code<3400 else 4 if code==3400 else 8
    keys=[]
    ref=None
    for i in range(n):
        q,_=string(b,p)
        p=mark(out,p,q,'fontUseKey')
        if i==0:
            assert b.startswith(FONT,p)
            p=mark(out,p,p+len(FONT),'classDeclaration')
        else:
            t=u16(b,p)
            if ref is None:
                ref=t
            assert t==ref and t>=0x8000
            p=mark(out,p,p+2,'classReference')
        q,key=string(b,p)
        keys.append(key)
        p=mark(out,p,q,'fontStyleKey')
        p=mark(out,p,p+width,'fontWordsUnknown')
    nenv=u16(b,p)
    assert nenv<256
    p=mark(out,p,p+2,'environmentCount')
    assert (nenv==0 and not b.startswith(ENV,p)) or (nenv>0 and b.startswith(ENV,p))
    return p,nenv,keys


def file_header_strings(b,code):
    a=(20 if code>=15000 else 16)+len(declare('su_CStringArray',0))
    assert b.startswith(declare('su_CStringArray',0),a-len(declare('su_CStringArray',0)))
    n=u16(b,a)
    p=a+2
    found=set()
    for _ in range(n):
        p,x=string(b,p)
        if x:
            found.add(x)
    return n,found


def environment(b,h,code,a,n,stop,out):
    p=mark(out,a,a+len(ENV),'classDeclaration')
    if h is None:
        return None,False
    tally,names=file_header_strings(h,code)
    choices=[]
    for m in re.finditer(rb'\xff\xfe\xff',b[p:stop]):
        z=p+m.start()
        try:
            end,name=string(b,z)
        except (AssertionError,IndexError,UnicodeError,struct.error):
            continue
        if end<=stop and name in names:
            choices.append((z,end,name))
    if len(choices)!=n or not choices or choices[0][0]!=p or len({x[2] for x in choices})!=n:
        return None,tally==n
    sizes=[]
    for i,(s,z,_) in enumerate(choices):
        mark(out,s,z,'environmentName')
        if i+1<n:
            end=choices[i+1][0]
            sizes.append(end-z)
            mark(out,z,end,'environmentBodyUnknown')
    return sizes,tally==n


def definition(f):
    header=next((s['data'] for s in f['streams'] if s['type']=='Header2'),None)
    doc,=[s for s in f['streams'] if s['type']=='Definition']
    b,code=doc['data'],f['version']
    out=[]
    transform,rotation,tr=image_transform(b,code,out)
    a,m,e,j=(b.find(sig) for sig in (LINE,MGR,BOM,JOURNAL))
    assert m>=0 and all(b.count(sig)<=1 for sig in (LINE,MGR,BOM,JOURNAL))
    line=line_table(b,a,m,out) if a>=0 else {}
    p,n,fonts=font_table(b,m,code,out)
    env,tally=environment(b,header,code,p,n,e if e>=p else len(b),out) if n else (None,False)
    if e>=0:
        q=mark(out,e,e+len(BOM),'classDeclaration')
        assert j==q+18
        mark(out,q,j,'billOfMaterialsWordsUnknown')
    if j>=0:
        q=mark(out,j,j+len(JOURNAL),'classDeclaration')
        q2,_=string(b,q)
        mark(out,q,q2,'journalName')
    return doc['id'],transform,rotation,tr,line,fonts,n,env,tally,out


def main(root,maps,dest):
    samples=set()
    c=Counter()
    by=defaultdict(Counter)
    sums=Counter()
    names=Counter()
    env_lengths=defaultdict(Counter)
    copy_counts=defaultdict(Counter)
    variants=defaultdict(Counter)
    err_max=shift_err=0.
    outside=[]
    ranges=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in samples:
            continue
        samples.add(sha)
        num,transform,rot,tr,line,fonts,n,env,tally,rs=definition(f)
        b=f['streams'][num]['data']
        assert f['streams'][num]['type']=='Definition'
        c['definitionStreams']+=1
        by[code]['definitionStreams']+=1
        c['lineStyleLists']+=bool(line)
        c['lineStyleRecords']+=len(line)
        c['lineFonts']+=len(fonts)
        c['environmentLists']+=n>0
        c['environmentMatchingHeaderCount']+=tally
        c['environmentReadViaHeaderNames']+=env is not None
        by[code]['environmentLists']+=n>0
        by[code]['environmentReadViaHeaderNames']+=env is not None
        if n and env is None:
            outside.append([sha[:8],code,n])
        if env is not None:
            env_lengths[code].update(env)
            c['environmentNamesRead']+=n
        for name,vals in line.items():
            variants[name][str(vals)]+=1
        for key in fonts:
            names[key]+=1
            if line:
                c['fontKeysWithLocalTable']+=1
                c['fontKeysFoundInLocalTable']+=key in line
        if tr:
            c['transformBlocks']+=1
            c['scaleIsOne']+=tr[3]==1
            c['translationNonZero']+=any(x!=0 for x in tr[:3])
        if rot is not None:
            c['rotationBlocks']+=1
            a,axyz,p=transform
            source=b[a:p]
            for label,vals in [(0,rot),(1,struct.unpack_from('<9d',b,a+8))]:
                err=max(abs(sum(vals[i*3+k]*vals[j*3+k] for k in range(3))-(i==j))
                        for i in range(3) for j in range(3))
                if label:
                    shift_err=max(shift_err,err)
                    c['shiftedRotationWithinTolerance']+=err<1e-12
                else:
                    err_max=max(err_max,err)
                    c['rotationWithinTolerance']+=err<1e-12
            for s in f['streams']:
                kind=s['type']
                if kind not in SCOPES:
                    continue
                buf=s['data']
                a2=buf.find(source)
                if a2<0:
                    continue
                copied=buf.count(source)
                copy_counts[kind]['streams']+=1
                copy_counts[kind]['copies']+=copied
                copy_counts[kind]['singleCopy']+=copied==1
                if kind=='DisplayLists':
                    arr=[]
                    for hit in re.finditer(re.escape(source),buf):
                        a2=hit.start()
                        if buf[a2-4:a2]!=bytes((0,0,0,1)):
                            continue
                        arr.extend([[a2,a2+72,'rotation3x3'],[a2+72,a2+96,'translation3'],
                                    [a2+96,a2+104,'transformScale']])
                    copy_counts[kind]['copiesWithFlag']+=len(arr)//3
                    if arr:
                        ranges.append([sha,s['id'],arr])
        assert all(x[1]<=y[0] for x,y in zip(rs,rs[1:])) and rs[-1][1]<=len(b)
        ranges.append([sha,num,rs])
        for a,z,k in rs:
            sums[k]+=z-a
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=c,bySaveCode=by,fieldBytes=sums,fontKeys=names,
                          stylePatterns=variants,environmentBodyWidths=env_lengths,
                          unresolvedEnvironment=outside,exactTransformCopies=copy_counts,
                          maxRotationDotError=err_max,maxShiftedRotationDotError=shift_err,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    root,maps,out=sys.argv[1:]
    main(Path(root),Path(maps),Path(out))
