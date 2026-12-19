"""Read VisualStates continuations between independently checked naming links."""
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import accumulate
from pathlib import Path
import gzip
import json
import lzma
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs

TRIPLET=re.compile(rb'\x01\x00\x00\x00[\x01\x02]\x00\x00\x00\x02\x00\x00\x00')
LITERAL=re.compile(rb'\xff\xff[\x00-\x09]\x00([\x08-\x50])\x00([A-Za-z_][A-Za-z_0-9]+)')
ALL_ONES=bytes([255])*16
BODY_CLASS_NAMES={'moCompFace_c','moCompFeature_c','moCompSolidBody_c','moCompSurfaceBody_c'}
# EXP-1168 measures this sentinel at +63 from the short-tag triplet.
SHIFTS=(-4,-2,2,4)
LENGTHS={
    8000:{65,66},9000:{65,66},10000:{65,66},11000:{89,90},
    12000:{98},13000:{101,102},14000:{102},15000:{101,102},
    16000:{101,102},17000:{106},18000:{106},19000:{106},
}


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def high(x):
    return 0x8000<=x<0xffff


def body_start(b,p,z):
    if p+20>z or TRIPLET.match(b,p) is None:
        return None
    small,tag=struct.unpack_from('<2H',b,p+14)
    q=p+18
    literal=None
    if tag==65535:
        got=LITERAL.match(b,p+16,z)
        if got is None or len(got[2])<got[1][0]:
            return None
        literal=got[2][:got[1][0]].decode('ascii')
        if literal not in BODY_CLASS_NAMES:
            return None
        q=p+22+got[1][0]
    elif not high(tag) or small!=12:
        return None
    if b[q:q+2]!=b'\x05\x80' or q+17>z:
        return None
    return q,literal,tag,small


def candidate(b,p,z,code):
    group=body_start(b,p,z)
    if group is None:
        return None
    q,lit,tag,small=group
    apparent_end=z-p-(q-p-18)
    if apparent_end not in LENGTHS.get(code,set()):
        return None
    inner=p+63+(q-p-18)
    footer='ordinary'
    if code>=11000:
        if b[inner:inner+16]!=ALL_ONES or inner+18>z:
            return None
        footer='allOnes'
    elif ALL_ONES in b[q:z-2]:
        return None
    return q,lit,tag,small,footer,inner if footer=='allOnes' else None


def load(path):
    p=path.read_bytes()
    return json.loads(lzma.decompress(p) if path.suffix=='.xz' else p)


def independent_marks(ranges):
    tables={}
    for h,i,c,k,steps,ids,anchors in json.loads(gzip.decompress(ranges.read_bytes())):
        if k!='VisualStates':
            continue
        groups=defaultdict(list)
        for p,q in anchors:
            groups[p].append(q)
        sites=dict(zip(accumulate(steps),ids))
        tables[h,i]=(groups,sites)
    return tables


def main(root,maps,ranges,selected,out):
    wanted=defaultdict(list)
    if selected.name!='-':
        for h,c,i,a,z in load(selected):
            wanted[h,i].append((a,z))
    marks=independent_marks(ranges)
    visited=set()
    by=defaultdict(Counter)
    admitted=[]
    not_admitted=[]
    literals=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in visited:
            continue
        visited.add(h)
        for s in f['streams']:
            i,b=s['id'],s['data']
            key=h,i
            if key not in marks:
                continue
            anchors,checked=marks[key]
            prefix=sorted(anchors)
            links=sorted(checked)
            T=by[c]
            if selected.name=='-':
                cases=[]
                for raw,z in zip(prefix,prefix[1:]):
                    j=bisect_left(links,z-2)-1
                    if j>=0 and links[j]+12<z:
                        cases.append((links[j]+12,z))
            else:
                cases=wanted.pop(key,())
            for a,z in cases:
                T['inputGaps']+=1
                T['inputBytes']+=z-a
                left=a-12
                if left not in checked or z not in anchors:
                    not_admitted.append([h,i,c,a,z,'missing independent endpoint'])
                    continue
                T['independentEndpoints']+=1
                old_i=bisect_left(prefix,z)-1
                old_p=prefix[old_i] if old_i>=0 else None
                prev_same=old_p is not None and b[old_p-2:old_p]==b[z-2:z]
                strict=old_p is not None and max(anchors[old_p])+16==a
                j=bisect_left(links,a)
                if j<len(links) and links[j]<z-2:
                    strict=False
                T['oldStrictPairRule']+=strict
                permitted=[]
                for m in TRIPLET.finditer(b,a,z):
                    p=m.start()
                    rr=body_start(b,p,z)
                    if rr and rr[1] is not None:
                        literals.append([h,i,c,p,z,*rr])
                    form=candidate(b,p,z,c)
                    if form is None:
                        continue
                    j=bisect_left(links,p)
                    if j<len(links) and links[j]<z-2:
                        T['candidateWithLaterCheckedLink']+=1
                        continue
                    permitted.append((p,form))
                if len(permitted)!=1 or not high(u16(b,z-2)):
                    not_admitted.append([h,i,c,a,z,'ambiguous or unsupported trailer',len(permitted)])
                    continue
                p,(q,lit,tag,small,footer,sentinel)=permitted[0]
                T['acceptedGaps']+=1
                T['acceptedTailBytes']+=z-p
                T['acceptedByOldStrictPairRule']+=strict
                T['samePreviousTopologyTag']+=prev_same
                T['literalInnerDeclarations']+=lit is not None
                T['triplet112']+=b[p+4]==1
                T['triplet122']+=b[p+4]==2
                T['allOnesVariant']+=sentinel is not None
                T['ordinaryVariant']+=sentinel is None
                for shift in SHIFTS:
                    T['shiftedStartMatches']+=candidate(b,p+shift,z,c) is not None
                    T['shiftedRightMatches']+=candidate(b,p,z+shift,c) is not None and (
                        p+63+q-p-18==sentinel if sentinel is not None else z+shift in anchors)
                one,two=u32(b,q+9),u32(b,q+13)
                T['nonzeroWordPair']+=bool(one or two)
                T['bothNonzeroWordPair']+=bool(one and two)
                T['equalWordPair']+=one==two
                T['equalNonzeroWordPair']+=one!=0 and one==two
                T['pairEqualsLeftFeatureID']+=one==two==checked[left]
                linked=[(r,u32(b,r+8),u32(b,r+12))for r in anchors[z]]
                T['pairEqualsRightFeatureID']+=one==two and any(one==x[1] for x in linked)
                values=[(j,u32(b,q+9+j),u32(b,q+13+j))for j in (-4,-2,0,2,4)]
                admitted.append([h,i,c,a,z,p,q,lit,tag,small,footer,sentinel,prev_same,strict,
                                 values,[checked[left],u32(b,a-4)],linked])
    assert not wanted
    counts=sum(by.values(),Counter())
    for key in ('shiftedStartMatches','shiftedRightMatches','pairEqualsLeftFeatureID',
                'pairEqualsRightFeatureID'):
        counts.setdefault(key,0)
    out.write_text(json.dumps(dict(totals=counts,bySaveCode=by,rows=sorted(admitted),
                                   rejected=sorted(not_admitted),literalAnchors=sorted(literals)),
                              sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
