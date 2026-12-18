"""EXP-836. Read the counted source-path selections of two older split features."""
from collections import Counter,defaultdict
import json
import math
import struct
import sys
from pathlib import Path

B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,192,203,406)]
from arrays import inputs,u16,u32
from broader_sketch_arrays import broad
from feature_nodes import candidates,features_tag,xml
from virtual import point_segment_options,walk

SHA='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b'
CASES=((1274,1278,755240,763602,771731,24,771943,771993),
       (838,847,773878,788589,836623,159,838113,838433))
TYPE=b'\xff\xff\0\0\x0e\0su_CDWordArray'
T=1e-9


def main(root,maps,dest):
    f=next(q for q in inputs(root,maps) if q['sha']==SHA)
    S,= [q for q in f['streams'] if q['id']==7]
    c,b=f['version'],S['data']
    assert c==8000 and S['type']=='Config-N-ResolvedFeatures'
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    G=[(p,i,N[i,n]) for p,z,i,n in candidates(b,features_tag(b)) if (i,n) in N]
    O=point_segment_options(b,c)
    fields,rows=[],[]
    def add(a,z,role):
        if a<z:
            fields.append([SHA[:8],7,a,z,'splitPathSelection.'+role])
    for sketch,owner,a,p,L,n,F,Z in CASES:
        r=max(q for q in G if q[0]<a)
        s=min(q for q in G if q[0]>p)
        assert (r[1:],s[1:])==((sketch,'Sketch'),(owner,'Feature'))
        assert s[0]<L<Z<min(q[0] for q in G if q[0]>s[0])
        if sketch==1274:
            assert u16(b,a)==8 and u16(b,a-2)==0x8c74
            (z,points),=walk(b,O,a+4,8,'point')
            assert z==756336 and u16(b,z)==6
            (stop,lines),=[v for v in walk(b,O,z+6,6,'line') if b[v[0]:v[0]+12]==bytes(12)]
            assert stop==757844
            arcs=[]
        else:
            q,=[q for q in broad(b,c) if q[0]==a]
            points=q[2]
            lines,arcs=q[3][:2]
            assert (len(points),len(lines),len(arcs),q[1])==(13,6,2,777001)
            stop=q[1]
        XY=[struct.unpack_from('<2d',b,v[3]+2) for v in points]
        assert all(math.isfinite(u) for v in XY for u in v)
        shape={}
        activeSecondary=set()
        first={}
        for k,A in enumerate((lines,arcs)):
            for q in A:
                _,start,stop1,values,_,_=q
                key,other=struct.unpack_from('<II',b,start)
                l,r,flag=struct.unpack_from('<3H',b,values)
                assert max(l,r)<len(XY)
                if flag==0:
                    continue
                assert flag==1 and key not in shape
                C=u16(b,stop1) if k else None
                if C is not None:
                    assert C<len(XY)
                    assert abs(math.dist(XY[l],XY[C])-math.dist(XY[r],XY[C]))<=T
                shape[key]=[l,r,C]
                first[key]=start
                activeSecondary.add(other)
        if owner==1278:
            assert shape=={1:[0,1,None]}
            sequence=[1]
        else:
            assert set(shape)=={2,3,4,13,14} and activeSecondary!={2,3,4,13,14}
            sequence=[2,14,4,13,3]
        incident=defaultdict(int)
        for l,r,_ in shape.values():
            incident[l]+=1
            incident[r]+=1
        assert sorted(incident.values())==[1,1]+[2]*(len(shape)-1)
        q0=shape[sequence[0]][0]
        if owner==847:
            q0=shape[sequence[0]][1]
        for k in sequence:
            l,r,_=shape[k]
            assert q0 in (l,r)
            q0=r if q0==l else l
        add(p-1,p,'rotationFlag')
        assert b[p-1]==1 and stop<p
        M=struct.unpack_from('<9d',b,p)
        V=[M[i:i+3] for i in (0,3,6)]
        assert max(abs(sum(a*z for a,z in zip(V[i],V[j]))-(i==j)) for i in range(3) for j in range(3))<1e-10
        add(p,p+72,'sourceRotation')
        add(p+72,p+96,'sourceInverseOriginMetres')

        assert u16(b,L)==n
        add(L,L+2,'selectionCount')
        current=L+2
        values=[]
        for j in range(n):
            if owner==1278 and j==0:
                assert b[current:current+len(TYPE)]==TYPE
                add(current,current+len(TYPE),'wordArrayClassDeclaration')
                current+=len(TYPE)
            else:
                assert u16(b,current)==0xe2fd
                add(current,current+2,'wordArrayClassReference')
                current+=2
            count=u16(b,current)
            assert count in (1,2,5)
            add(current,current+2,'pathKeyCount')
            current+=2
            seq=struct.unpack_from(f'<{count}I',b,current)
            assert all(k in shape for k in seq)
            add(current,current+4*count,'sourcePathPKeys')
            current+=4*count
            values.append(seq)
        assert current==F and u16(b,F)==n and F+2+2*n==Z
        U=list(b[F+2:F+2+n]);W=list(b[F+2+n:Z])
        assert set(U)==set(W)=={0,1} and U!=W
        add(F,F+2,'twoFlagArrayCount')
        add(F+2,F+2+n,'firstFlagBytesUnknown')
        add(F+2+n,Z,'secondFlagBytesUnknown')
        counts=Counter(values)
        assert counts==({(1,):24} if owner==1278 else {(2,):72,(3,):72,(2,3):2,(2,3,4,13,14):13})
        profile=[(k,XY[shape[k][0]],XY[shape[k][1]],None if shape[k][2] is None else XY[shape[k][2]])
                 for k in sequence]
        report=dict(sketch=sketch,feature=owner,table=[L,F,Z],count=n,rotation=p,
                    distinctKeys=[(v,counts[v]) for v in sorted(counts)],namedPath=sequence,pointArray=a,
                    booleanPairs=sorted((list(k),v) for k,v in Counter(zip(U,W)).items()),
                    sourceOffsets=first)
        if str(dest)=='-':
            report.update(profile=profile,M=M,T=struct.unpack_from('<3d',b,p+72))
        rows.append(report)
    if str(dest)=='-':
        print(json.dumps(dict(file=SHA,stream=7,rows=rows),separators=(',',':')))
    else:
        dest.write_text(json.dumps(dict(file=SHA,stream=7,save=c,rows=rows,fields=sorted(fields)),
                                   separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
