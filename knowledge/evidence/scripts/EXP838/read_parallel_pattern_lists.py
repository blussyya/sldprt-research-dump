"""EXP-838. Distinguish the two sketch pattern records and their saved arc links."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{k}') for k in (837,193)]
from read_versioned_split_selections import halves,inputs,tag,features_tag,candidates,xml,broad
from relations import relation

LITERAL=tag('sgLinearPattCntDim')
LIMIT=1e-9
SMALL=1e-12
Q='daa6e9e9'


def count_dimension(b,at,short,parameter):
    end=at+2 if short else at+len(LITERAL)
    assert (b[at:end]==LITERAL if not short else 0x8000<=halves(b,at,1)[0]<0xffff)
    assert b[end:end+4]==bytes(4)
    assert all(0x8000<=x<0xffff for x in halves(b,end+4,2))
    q=end+8
    assert b[q:q+8]==b'\xff\xfe\xff\x02'+parameter.encode('utf-16-le')
    assert b[q+8:q+30]==bytes.fromhex('0000000000000040ffffffff00000000fffeff000000')
    size=q+30
    n=struct.unpack_from('<I',b,size)[0]
    assert 1<n<512
    m=size+28
    assert struct.unpack_from('<IHH',b,m)==(76,2,0)
    assert b[m+8:m+16]==(bytes(8) if not short else bytes(4)+b'\x01\0\0\0')
    stride=m+16
    s=struct.unpack_from('<d',b,stride)[0]
    assert 1e-7<s<10 and halves(b,stride+8,1)==(1,)
    return size,n,stride,s


def header(b,a,n):
    assert struct.unpack_from('<IHHHHH',b,a+8)==(1,0,1,n,1,n)
    v=struct.unpack_from('<2d',b,a+26)
    assert abs(math.hypot(*v)-1)<=SMALL
    return v


def records(b,start,c,n):
    end=start+2+131*n
    assert 2<=n<3000 and end+6<=len(b) and b[end:end+4]==bytes(4) and 0x8000<=halves(b,end+4,1)[0]<0xffff
    out=[]
    for j in range(n):
        p=start+2+131*j
        q,t,offset,hs=relation(b,p,c,2)
        assert (q-p,t,offset)==(107,57,29)
        assert b[q-32:q-24]==b'\xff'*8
        f=halves(b,q,12)
        assert f[:2]==(65535,65535) and f[2] in (0,1)
        assert f[5]==j and 0<=min(f[3:5])<=max(f[3:5])<n
        assert 0<f[6]==f[10] and f[7:10]==(1,0,0) and f[11]==0
        assert hs[0][0]==hs[1][0]
        out.append((p,q,hs[0][0],hs[0][1],hs[1][1],f[2],f[3],f[4],f[6]))
    return end,out


def read(f,i,b,at,emit=None):
    a0=at-92
    if f['version']<18000 or b[a0-2:a0]!=b'\x02\0':
        return None
    x,n,p,S=count_dimension(b,at,False,'D3')
    u=header(b,a0,n)
    a1=p+10
    at1=a1+92
    # The code-19000 second row reuses the first row's dimension class.
    y,m,q,V=count_dimension(b,at1,True,'D7')
    v=header(b,a1,m)
    assert u==v and n!=m and S!=V
    r=q+10
    j=halves(b,r,1)[0]
    e,R=records(b,r,f['version'],j)
    if not emit:
        return (f['sha'][:8],f['version'],i,at,n,m,j)
    for a,t,ordinal,s in [(a0,at,x,p),(a1,at1,y,q)]:
        emit(a+14,a+22,'repeatedCounts')
        emit(a+26,a+42,'signedDirection')
        emit(t,t+(len(LITERAL) if a==a0 else 2),'literalCountClass' if a==a0 else 'shortCountClass')
        emit(ordinal,ordinal+4,'countDimensionInteger')
        emit(s,s+8,'pitchMetres')
    emit(r,r+2,'relationCount')
    return [x,y],[(u,n,S),(v,m,V)],r,e,R


def circle(b,A):
    points=[struct.unpack_from('<2d',b,x[3]+2) for x in A[2]]
    V=[]
    for row in A[3][1]:
        a,z=halves(b,row[3],2)
        h=halves(b,row[2],1)[0]
        assert max(a,z,h)<len(points)
        u,v,w=(points[j] for j in (a,z,h))
        radius=math.dist(u,w)
        assert a==z
        V.append((struct.unpack_from('<I',b,row[1])[0],u,v,w,radius))
    return V


def check(f,s,at):
    i,b=s['id'],s['data']
    fields=[]
    def emit(a,z,k):
        assert a<z
        fields.append([Q,i,a,z,'parallelPattern.'+k])
    values,H,start,end,R=read(f,i,b,at,emit)
    kw=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    G=[(p,j,N[j,n]) for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in N]
    expected=[(225952,316,'Sketch'),(278458,330,'Extrusion')]
    assert ([max(q for q in G if q[0]<start),min(q for q in G if q[0]>end)])==expected
    C,=[v for v in broad(b,f['version']) if expected[0][0]<v[0]<v[1]<at]
    assert C[0:2]==(226131,243557)
    A=circle(b,C)
    assert len(A)==33==len({a[0] for a in A})
    outcome=Counter()
    rows=[]
    for k,(p,q,tag,a,z,mode,L,J,ordinal) in enumerate(R):
        assert tag==0x80d3 and mode==(k>=16)
        direction,N,pitch=H[mode]
        predicted=tuple(d*(pitch*ordinal) for d in direction)
        got=None
        controls={}
        if max(a,z)>=len(A):
            result='absentTarget'
        else:
            left,right=A[a],A[z]
            def test(V,j=z):
                if j>=len(A):
                    return None
                return max(math.dist(tuple(x+y for x,y in zip(P,V)),T)
                           for P,T in zip(left[1:4],A[j][1:4]))
            got=test(predicted)
            result='translated' if got<=LIMIT else 'savedTargetDiffers'
            controls['opposite']=test(tuple(-x for x in predicted))
            controls['otherPitch']=test(tuple(x*(H[1-mode][2]*ordinal) for x in direction))
            controls['nextTarget']=test(predicted,z+1)
            assert all(x is None or x>LIMIT for x in controls.values())
        outcome[(mode,result)]+=1
        fields0=((0,29,'relationPrefixUnknown'),(29,33,'relationType'),(33,35,'handleCount'),
                 (35,43,'relationHeaderUnknown'),(43,45,'sourceHandleClass'),
                 (45,47,'sourceSlot' if result=='translated' else 'sourceSlotMeaningUnknown'),
                 (47,55,'sourceHandleTailUnknown'),(55,57,'targetHandleClass'),
                 (57,59,'targetSlot' if result=='translated' else 'targetSlotMeaningUnknown'),
                 (59,67,'targetHandleTailUnknown'),(67,107,'relationTailUnknown'))
        for a0,z0,label in fields0:
            emit(p+a0,p+z0,label)
        emit(q,q+4,'suffixSentinelUnknown')
        emit(q+4,q+6,'patternSelector')
        emit(q+6,q+8,'previousRow' if R[L][7]==k else 'nonreciprocalPreviousUnknown')
        emit(q+8,q+10,'nextRow' if R[J][6]==k else 'nonreciprocalNextUnknown')
        emit(q+10,q+12,'currentRow')
        emit(q+12,q+14,'instanceOrdinal' if result=='translated' else 'instanceOrdinalMeaningUnknown')
        emit(q+14,q+20,'instanceFlagsUnknown')
        emit(q+20,q+22,'repeatedInstanceOrdinal' if result=='translated' else 'repeatedInstanceOrdinalMeaningUnknown')
        emit(q+22,q+24,'suffixFlagUnknown')
        rows.append(dict(row=k,start=p,pattern=mode,ordinal=ordinal,sourceSlot=a,targetSlot=z,
                         previous=L,next=J,reciprocalPrevious=R[L][7]==k,reciprocalNext=R[J][6]==k,
                         result=result,maxMetres=got,controls=controls))
    assert outcome=={(0,'translated'):16,(1,'translated'):7,(1,'savedTargetDiffers'):6,(1,'absentTarget'):5}
    assert (start,end)==(249253,253709)
    O=struct.unpack_from('<6dB3d',b,276029)
    T=struct.unpack_from('<3d',b,278359)
    assert O==(0.,0.,.003175,0.,0.,1.,0,0.,0.,-.003175) and O[-3:]==T
    emit(276029,276053,'sketchOrigin')
    emit(276053,276077,'sketchNormal')
    emit(276077,276078,'sketchRotationAbsent')
    emit(276078,276102,'sketchInverseOrigin')
    emit(278359,278383,'copiedSketchInverseOrigin')
    assert len(fields)==len(set(map(tuple,fields)))
    return dict(file=f['sha'],stream=i,save=f['version'],sketch=316,cut=330,rows=rows,
                countOffsets=values,patterns=[list(h[1:]) for h in H],fields=sorted(fields),
                geometry={'origin':O[:3],'normal':O[3:6],
                          'circles':[[j,P,w,r] for j,(P,_,__,w,r) in enumerate(A)]})


def main(root,maps,mode,destination):
    files=set()
    found=[]
    case=None
    for f in inputs(root,maps):
        d=f['sha']
        if d in files:
            continue
        files.add(d)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            for m in re.finditer(re.escape(LITERAL),s['data']):
                try:
                    z=read(f,s['id'],s['data'],m.start())
                except (AssertionError,IndexError,struct.error,TypeError):
                    continue
                if z is not None:
                    found.append(z)
                if (d[:8],s['id'],m.start())==(Q,10,248951):
                    case=check(f,s,m.start())
    if mode=='original':
        assert len(files)==217 and case is not None
    else:
        assert mode=='outside' and len(files)==1000 and case is None
    if str(destination)=='-':
        print(json.dumps(case,separators=(',',':')))
    else:
        if case:
            del case['geometry']
        destination.write_text(json.dumps(dict(files=len(files),exactLayouts=sorted(found),original=case),
                                          separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    root,maps,mode,out=sys.argv[1:]
    main(Path(root),Path(maps),mode,Path(out))
