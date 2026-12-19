"""Check short face footers, an inline appearance, and old appearance copies."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():
    BASE=Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (1282,340,183,327,236)]
from arrays import inputs
from check_expanded_appearance import expand, KINDS
from body_property_prefix import PROP,prefix as property_prefix,style
from expanded_face_arrays import check_bounds
from prefixes import classify
from repeated_appearances import CLASS,prefix

HEAD=struct.pack('<III',0,1,0xffffffff)
BAD=(AssertionError,IndexError,TypeError,ValueError,struct.error)
CONTROL=(-4,-2,2,4)


def short(b,p):
    if p<0 or p+26>len(b) or b[p:p+14]!=HEAD+bytes(2):
        return
    w,c,z=struct.unpack_from('<III',b,p+14)
    if 0<w and 0<c<=65535 and z==0:
        return c


def candidates_from_maps(b,part):
    faces=[(a,z) for a,z,k,*_ in part.get('spans',[]) if k=='displayGeometry']
    for (a,z),(u,_) in zip(faces,faces[1:]):
        try:
            result=check_bounds(b,z,u,classify(b,a,z))
        except BAD:
            continue
        if result and result[3] is not None:
            yield result[3],u-10


def lineage(b,p,stop,style_at):
    a=p+14
    if b[p:p+12]!=HEAD or b[a-2:a]!=b[style_at:style_at+2] or a+12>=stop:
        return None
    try:
        r=prefix(b,a+12)
    except BAD:
        return None
    if r and r[-1]<=stop:
        return [a-2,a,a+4,a+12,r[1],r[2],r[-1]]


def longest(a,b):
    for i,x in enumerate(a):
        if i>=len(b) or x!=b[i]:
            return i
    return len(a)


def appearance_proofs(b,sources,c,scope,C):
    if c not in (1500,1950,3400):
        return []
    candidates=[]
    for pos in re.finditer(CLASS,b):
        p=pos.start()
        for kind,i,source in sources:
            for hit in re.finditer(CLASS,source):
                q=hit.start()
                n=longest(b[p:p+240],source[q:])
                if n>=98 and len(set(b[p+26:p+n]))>=8:
                    C['literalCopyControl']+=sum(b[p:p+n]==source[q+k:q+k+n]for k in CONTROL)
                    candidates.append((p,p+n,kind,i,q,'visualDeclarationCopy'))
    if not candidates:
        return []
    by_start=defaultdict(list)
    for p,z,kind,i,q,role in candidates:
        by_start[p].append((p,z,kind,i,q,role))
    extended=[]
    for p,z,kind,i,q,role in candidates:
        source=next(a for k,j,a in sources if (k,j)==(kind,i))
        for a,end,left,right in scope:
            if c==1950 and left=='legacyDisplayStripStart.tailZeroUnknown':
                x=a+6
                n=min(end-x,z-(p+26))
                if n>=64 and b[x:x+n]==source[q+26:q+26+n]:
                    extended.append((x,x+n,kind,i,q+26,'appearanceBodyCopy'))
            if c==3400 and left=='legacyAppearance.fourScalarFieldsUnknown':
                lead=prefix(b,p+26+12)
                if lead is None or lead[-1]>a:
                    continue
                x=lead[-1]
                n=min(end-a,z-x)
                if n>=64 and b[a:a+n]==source[q+x-p:q+x-p+n]:
                    extended.append((a,a+n,kind,i,q+x-p,'appearanceScalarTailCopy'))
    return sorted(set(candidates+extended))


def main(root,maps,reader,out,scope_path=None):
    scope=defaultdict(list)
    old=defaultdict(list)
    if scope_path is not None:
        for h,c,i,j,k,a,z,left,right,n in json.loads(scope_path.read_text()):
            scope[h,i,j].append((a,z,left,right))
        r=json.loads(gzip.decompress((BASE/'EXP390/ranges.json.gz').read_bytes()))
        for v in r:
            h,i,j,c,p,at,kind,*_=v
            if kind=='earlierWord' and c in (4400,4700):
                old[h,i,j].append((p,at))
    C=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        h=f['sha']
        c=f['version']
        if c not in (1500,1950,3400,4400,4700):
            continue
        g=C[c]
        src=[(s['type'],s['id'],s['data'])for s in f['streams']if s['type']=='Config-N']
        for s in f['streams']:
            if s['type']not in KINDS:
                continue
            for j,p in enumerate(s['parts']):
                key=h,s['id'],j
                b=expand(s,p,reader)
                selected=scope.get(key,())
                g['sections']+=1
                A=appearance_proofs(b,src,c,selected,g)
                g['copies']+=len(A)
                compact=[]
                longer=[]
                P=b.find(PROP)
                sa=None
                if P>=0 and b.count(PROP)==1:
                    try:
                        e=property_prefix(b,P)[2]
                        sa=style(b,e)[1]
                    except BAD:
                        pass
                if scope_path:
                    T={a-18:z for a,z,_,right in selected if right=='display.faceTag'}
                    pairs=[(a,T[a])for a,q in old[key]if a in T]
                else:
                    pairs=list(candidates_from_maps(b,p))
                for a,z in pairs:
                    g['bounded']+=1
                    if b[a:a+12]!=HEAD:
                        continue
                    g['expectedHead']+=1
                    next_class=struct.unpack_from('<H',b,z)[0]
                    if not 0x8000<=next_class<0xffff:
                        continue
                    if a+26==z and short(b,a) is not None:
                        compact.append([a,z])
                        g['compact']+=1
                        g['compactShift']+=sum(short(b,a+k)is not None for k in CONTROL)
                    elif sa is not None and (v:=lineage(b,a,z,sa)) is not None:
                        longer.append([a,z,v])
                        g['shortAppearance']+=1
                        g['appearanceShift']+=sum(lineage(b,a+k,z,sa)is not None for k in CONTROL)
                if A or compact or longer:
                    rows.append([h,s['id'],j,c,s['type'],A,compact,longer])
    out.write_text(json.dumps(dict(byCode=C,rows=sorted(rows)),separators=(',',':'),sort_keys=True)+'\n')
    print(json.dumps(C,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
