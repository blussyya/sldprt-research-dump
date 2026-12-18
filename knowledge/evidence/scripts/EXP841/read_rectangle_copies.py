"""EXP-841. Read the two surviving translations of a mirrored pair of rectangles."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{j}') for j in (837,193)]
from read_versioned_split_selections import halves,inputs,tag,features_tag,candidates,xml,broad,read_parameter
from relations import relation

KEY='7765d286'
BAR=1e-9


def compare(a,b):
    return min(max(math.dist(q,r) for q,r in zip(a,b)),max(math.dist(q,r) for q,r in zip(a,b[::-1])))


def read(f,s):
    b,i,c=s['data'],s['id'],f['version']
    assert (i,c)==(8,12000)
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(q.get('id')),q.get('Name')):q.tag for q in xml(kw) if q.get('id') and q.get('Name')}
    heads=[(p,j,N[j,k]) for p,_,j,k in candidates(b,features_tag(b)) if (j,k) in N]
    A,=[v for v in broad(b,c) if v[0]==53042]
    assert A[1]==59616 and len(A[2])==26 and len(A[3][0])==20 and not A[3][1]
    assert max(q for q in heads if q[0]<A[0])==(52861,118,'Sketch')
    assert min(q for q in heads if q[0]>A[1])==(81924,137,'Extrusion')
    XY=[struct.unpack_from('<2d',b,q[3]+2) for q in A[2]]
    lines=[]
    for v in A[3][0]:
        a,z,active=halves(b,v[3],3)
        assert active in (0,1) and 0<=min(a,z)<max(a,z)<len(XY)
        lines.append((a,z,active,struct.unpack_from('<I',b,v[1])[0]))
    assert len({q[3] for q in lines if q[2]})==16
    assert lines[0]==(5,6,0,0)
    axis=XY[5][0]
    assert axis==XY[6][0] and XY[5][1]<XY[6][1]

    literal=tag('sgLinearPattCntDim')
    P=tag('moIntegerParameter_c')
    at=66738
    assert (b[at:at+len(literal)],b[at+len(literal):at+len(literal)+4])==(literal,bytes(4))
    p=at+len(literal)+4
    assert b[p:p+len(P)]==P
    g=p+len(P)
    assert b[g:g+10]==bytes.fromhex('0480fffeff0244003300')
    assert b[g+10:g+32]==bytes.fromhex('0000000000000040ffffffff00000000fffeff000000')
    assert g+32==66824 and struct.unpack_from('<I',b,g+32)==(2,)
    assert struct.unpack_from('<IHH',b,66851)==(76,2,0)
    assert b[66859:66867]==bytes(4)+bytes.fromhex('01000000')
    dist=struct.unpack_from('<d',b,66867)[0]
    assert dist==.01269 and halves(b,66875,2)==(0,20)
    assert b[66328:66328+len(tag('moLineRef_w'))]==tag('moLineRef_w')
    u=struct.unpack_from('<2d',b,66266)
    assert abs(u[0])<=1e-12 and u[1]==-1 and abs(math.hypot(*u)-1)<=1e-12
    assert halves(b,66254,4)==(2,1,2,1)
    step=tuple(x*dist for x in u)

    def segment(j):
        a,z,_,__=lines[j]
        return XY[a],XY[z]
    def reflected(V,mid):
        return [(2*mid-x,y) for x,y in V]
    def translate(V,q):
        return [(x+q[0],y+q[1]) for x,y in V]
    def exact(src,target):
        if max(src,target)>=len(lines):
            return ('absent',None,None,None)
        q,p=segment(src),segment(target)
        m=compare(reflected(q,axis),p)
        t=compare(translate(q,step),p)
        return ('translated' if t<=BAR else 'reflected' if m<=BAR else 'geometryDiffers',
                m,t,compare(translate(q,tuple(-x for x in step)),p))

    rows=[]
    fields=[]
    def mark(a,z,k):
        fields.append([KEY,i,a,z,'rectangleCopies.'+k])
    mark(66254,66262,'directionCountCopies')
    mark(66266,66282,'signedDirection')
    mark(66328,66328+len(tag('moLineRef_w')),'externalLineReferenceClass')
    mark(at,at+len(literal),'countDimensionClass')
    mark(p,p+len(P),'integerParameterClass')
    mark(g+32,g+36,'typedInstanceCount')
    mark(66867,66875,'pitchMetres')
    mark(66877,66879,'relationCount')
    result=Counter()
    for j in range(20):
        p=66879+j*126
        q,k,offset,H=relation(b,p,c,2)
        assert (q-p,k,offset)==(106,57,28) and H[0][0]==H[1][0]==0x828d
        typ,L,R,own,ord,a7,b7,f0,f1,f2=halves(b,q,10)
        assert typ==(j>=12) and own==j and ord==a7==b7==1 and f0==f1==f2==0
        assert max(L,R)<20
        src,tgt=(v[1] for v in H)
        mode,m,t,v=exact(src,tgt)
        result[(typ,mode)]+=1
        if typ==1:
            assert mode=='translated' and v>BAR
            expected=compare(translate(segment(src),step),segment(tgt+1)) if tgt+1<len(lines) else None
            assert expected is None or expected>BAR
            assert halves(b,66879+126*L+106,10)[2]==j and halves(b,66879+126*R+106,10)[1]==j
        for x,y,n in ((0,28,'relationPrefixUnknown'),(28,32,'relationKind'),(32,34,'handleCount'),
                      (34,42,'relationHeaderUnknown'),(42,44,'sourceClass'),
                      (44,46,'sourceSlot' if typ else 'sourceSlotMeaningUnknown'),
                      (46,54,'sourceTailUnknown'),(54,56,'targetClass'),
                      (56,58,'targetSlot' if typ else 'targetSlotMeaningUnknown'),
                      (58,66,'targetTailUnknown'),(66,106,'relationFieldsUnknown'),
                      (106,108,'patternSelector'),(108,112,'reciprocalLinks' if typ else 'linkFieldsUnknown'),
                      (112,114,'rowIndex'),(114,116,'instanceOrdinal' if typ else 'ordinalMeaningUnknown'),
                      (116,126,'relationFlagsUnknown')):
            mark(p+x,p+y,n)
        rows.append(dict(row=j,selector=typ,src=src,tgt=tgt,case=mode,reflectMetres=m,
                         translationMetres=t,reversedMetres=v))
    assert result=={(0,'reflected'):2,(0,'geometryDiffers'):6,(0,'absent'):4,(1,'translated'):8}

    unused={j for j,v in enumerate(lines) if v[2]}
    loops=[]
    while unused:
        j=min(unused)
        route=[j]
        unused.remove(j)
        V=set(lines[j][:2])
        while next0:=(sorted(i for i in unused if V&set(lines[i][:2]))):
            unused.difference_update(next0)
            route.extend(next0)
            V.update(a for i in next0 for a in lines[i][:2])
        assert len(route)==len(V)==4
        U=[XY[k] for k in V]
        C=[sorted({p[j] for p in U}) for j in (0,1)]
        assert {tuple(p) for p in U}=={(x,y) for x in C[0] for y in C[1]}
        loops.append(dict(slots=sorted(route),corners=sorted(U),xmin=min(C[0]),ymax=max(C[1])))
    assert len(loops)==4
    L,topRight,bottomLeft,bottomRight=sorted(loops,key=lambda p:(-round(p['ymax'],9),p['xmin']))
    verify=[]
    for group,transform in ((topRight,lambda q:reflected(q,axis)),(bottomLeft,lambda q:translate(q,step)),
                             (bottomRight,lambda q:translate(reflected(q,axis),step))):
        P=[[j,compare(transform(segment(j)),segment(k)),k] for j in L['slots'] for k in group['slots']]
        E=[(j,k,v) for j,v,k in P if v<=BAR]
        assert len(E)==len({q[0] for q in E})==len({q[1] for q in E})==4
        verify.extend(E)
    M=struct.unpack_from('<9d',b,81681)
    T=struct.unpack_from('<3d',b,81753)
    assert M==(1.,0.,0.,0.,0.,-1.,0.,1.,0.) and T==(0.,0.,0.)
    assert b[81680]==1 and struct.unpack_from('<d',b,81777)==(1.,)
    d,depth=read_parameter(b,83707,'D1')
    assert (d,depth)==(83739,.00325)
    mark(81680,81681,'rotationPresent')
    mark(81681,81753,'sketchRotation')
    mark(81753,81777,'sketchInverseOrigin')
    mark(d,d+8,'bossDepthMetres')
    geometry=dict(seed=L['corners'],arrays=[q['corners'] for q in loops],
                  direction=step,mirrorAxis=axis,rotation=M,inverseOrigin=T)
    return dict(file=f['sha'],stream=i,save=c,sketch=118,feature=137,distance=dist,depth=depth,
                rows=rows,matchedRectangleEdges=verify,geometry=geometry,fields=sorted(fields))


def main(root,maps,out):
    f=next(f for f in inputs(root,maps) if f['sha'].startswith(KEY))
    s=next(q for q in f['streams'] if q['id']==8 and q['type']=='Config-N-ResolvedFeatures')
    R=read(f,s)
    if str(out)=='-':
        del R['fields']
        print(json.dumps(R,separators=(',',':')))
    else:
        del R['geometry']
        out.write_text(json.dumps(R,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
