"""EXP-805. Pair the counted fillet inputs with the earlier naming objects."""
from collections import Counter
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,203,790)]
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import read_parameter,tag

KEY=bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
EDGE=bytes.fromhex('010000000000000004000000')
DOC=bytes.fromhex('17823002')
PART='daa6e9e9'


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def short(v):
    return 0x8000<=v<0xffff


def locate(root,maps):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==PART)
    assert f['version']==19000
    s=next(s for s in f['streams'] if s['id']==10)
    assert s['type']=='Config-N-ResolvedFeatures'
    b=s['data']
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    ids={(int(x.get('id')),x.get('Name')) for x in xml(kw) if x.get('id') and x.get('Name')}
    a=b.index(tag('Fillet_c'))+len(tag('Fillet_c'))
    Q=list(candidates(b,features_tag(b)))
    owner,=[q for q in Q if q[0]==a and (q[2],q[3]) in ids]
    assert owner[2]==383
    z=min((q[0] for q in Q if q[0]>a),default=len(b))
    radius_obj=b.index(tag('edgeRadiusObject_c'),a,z)
    edge_heads=[m.start()+a-22 for m in re.finditer(re.escape(KEY),b[a:radius_obj])
                if m.start()>=22 and b[a+m.start()-20:a+m.start()-8]==EDGE]
    assert len(edge_heads)==44 and len({u16(b,q) for q in edge_heads})==1
    key=u16(b,edge_heads[0])
    assert short(key)
    C=radius_obj-28
    outer=u16(b,C)
    assert short(outer) and b[C:C+12]==struct.pack('<6H',outer,0,outer,0,outer,0)
    assert b[C+12:C+24]==bytes(12) and (u16(b,C+24),u16(b,C+26))==(outer,1)
    list_at=C-44*152-4
    assert (u16(b,list_at),u16(b,list_at+2))==(outer,44)
    comp=list_at+4
    rows=[]
    for j in range(44):
        o=comp+152*j
        e=component(b,o)
        assert e is not None
        rows.append([o,*e])
    tags1,tags2,body_ids=({q[k] for q in rows} for k in (1,2,3))
    assert len(tags1)==len(tags2)==1 and body_ids=={115}
    refs=[q[-1] for q in rows]
    assert len(set(refs))==44 and sorted(refs,reverse=True)==refs
    features={i for p,z,i,n in Q if p<a and (i,n) in ids}
    forward=refs[::-1]
    named=[]
    for j,(p,q) in enumerate(zip(edge_heads,edge_heads[1:]+[list_at])):
        assert short(u16(b,p)) and b[p+2:p+14]==EDGE and b[p+22:p+38]==KEY
        n=[]
        for m in re.finditer(re.escape(DOC),b[p:q]):
            k=p+m.start()
            if k<p+44 or b[k-2:k]!=bytes(2) or not short(u16(b,k-4)):
                continue
            i=u32(b,k+4)
            sec=u32(b,k+8)
            assert i in features and 700_000_000<=sec<=2_000_000_000
            n.append([k-4,i])
        assert len(n) in (5,6,7)
        names=len(n)
        if j+1<len(forward):
            assert forward[j+1]-forward[j]==1+2*names
        named.append([p,q,forward[j],names,n])
    assert all(component(b,p+x) is None for p,*_ in rows for x in (-2,2))
    widths=[abs(x-y) for x,y in zip(refs,refs[1:])]
    shifted=sum(abs(refs[j+1]-refs[j])!=1+2*named[j][3] for j in range(43))
    assert shifted
    assert len(widths)==43
    lit=b.index(tag('ThreeDRadiusDim_c'),radius_obj,z)+len(tag('ThreeDRadiusDim_c'))
    at,val=read_parameter(b,lit+6,'D1')  # little-endian f64, metres
    assert val==0.003175 and u32(b,lit)==1
    centre=at+32
    assert b[centre:centre+24]==b[centre+24:centre+48]
    example=next(p for p in range(at+80,z) if component(b,p) is not None)
    assert component(b,example)[-1]==refs[0]
    return f['sha'],s['id'],len(b),a,z,list_at,C,radius_obj,at,centre,val,example,rows,named,shifted


def component(b,a):
    if not 0<=a<=len(b)-152:
        return None
    A,B=u16(b,a),u16(b,a+2)
    if not short(A) or not short(B) or b[a+4:a+11]!=bytes.fromhex('02000000000000'):
        return None
    h,k=struct.unpack_from('<II',b,a+11)
    if k not in (0,h) or b[a+19:a+47]!=bytes(28):
        return None
    if b[a+47:a+63]!=b'\xff'*16 or b[a+63:a+83]!=bytes(20):
        return None
    if u32(b,a+83)!=19000 or b[a+87] or b[a+90:a+152]!=bytes(62):
        return None
    v=u16(b,a+88)
    if not 0<v<0x7fff:
        return None
    return A,B,h,k,v


def main(root,maps,dest):
    d,i,n,a,z,L,C,obj,at,centre,r,example,rows,edges,shifted=locate(root,maps)
    fields=[]
    def add(p,q,k):
        fields.append([d[:8],i,p,q,'filletSelection.'+k])
    add(L,L+2,'listShortTag')
    add(L+2,L+4,'edgeCount')
    for o,_,_,h,k,ref in rows:
        add(o,o+2,'edgeComponentShortTag')
        add(o+2,o+4,'componentShortTag')
        add(o+4,o+11,'componentHeaderUnknown')
        add(o+11,o+15,'bodyAtom')
        add(o+15,o+19,'secondBodyWordUnknown')
        add(o+19,o+47,'componentWordsUnknown')
        add(o+47,o+63,'componentSentinel')
        add(o+63,o+83,'componentEndUnknown')
        add(o+83,o+87,'saveCodeCopy')
        add(o+87,o+88,'referenceLeadUnknown')
        add(o+88,o+90,'localEdgeReference')
        add(o+90,o+152,'componentTailUnknown')
    for p in range(C,C+12,4):
        add(p,p+2,'listShortTag')
        add(p+2,p+4,'emptyCount')
    add(C+12,C+24,'listSpacerUnknown')
    add(C+24,C+26,'listShortTag')
    add(C+26,C+28,'radiusCount')
    add(obj,obj+len(tag('edgeRadiusObject_c')),'radiusObjectDeclaration')
    add(centre,centre+24,'radiusCentreMetres')
    add(centre+24,centre+48,'radiusCentreCopyMetres')
    add(example+88,example+90,'measuredLocalEdgeReference')
    K=dict(part=d,stream=i,feature=383,fields=sorted(fields),selection=rows,
           namedEdges=edges,numRefDeltas=43,wrongOrderMisses=shifted,
           shiftedComponentStarts=0,scalar=at,radius=r,centre=centre,
           radiusObject=obj,selectionBounds=[L,C],displayReference=example+88,
           secondBodyWords=Counter(q[4] for q in rows))
    dest.write_text(json.dumps(K,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
