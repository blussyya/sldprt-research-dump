"""EXP-848. Read earlier edge midpoints and the two signed flange directions."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'EXP837'),str(BASE/'EXP790')]
from read_versioned_split_selections import inputs,candidates,features_tag,xml
from verify_template_radii import read_parameter

CASES={
    '636b653d':(8,12000,163,169,48738,48924,1,11482,(657,80),(650,105)),
    '86514282':(9,14000,57,81,174627,174817,4,130477,(16112,44),(16022,102)),
}


def class_at(b,a,name):
    assert b[a:a+6]==struct.pack('<3H',65535,1,len(name))
    z=a+6+len(name)
    assert b[a+6:z]==name
    return z


def value(b,a,fmt):
    return struct.unpack_from('<'+fmt,b,a)[0]


def read(f,s):
    d=f['sha'][:8]
    i,code,modifier,child,a,g,n,radius,prior,after=CASES[d]
    assert (s['id'],f['version'])==(i,code)
    b=s['data']
    K=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
    nodes={(int(q.get('id')),q.get('Name')):q.tag for q in xml(K) if q.get('id') and q.get('Name')}
    records={j:p for p,_,j,k in candidates(b,features_tag(b)) if (j,k) in nodes and p<a}
    assert records[modifier]<records[child]<a
    assert value(b,a-2,'H')==n
    first=class_at(b,a,b'moMultiEdgeFlangeDataPerEdge_c')
    geom=class_at(b,g,b'moLinearEdgeGeom_c')
    q,R=read_parameter(b,radius-32,'D1')
    assert q==radius and 0<R<.01
    if n==4:
        for j in (139494,148405,157316):
            assert read_parameter(b,j-32,'D1')==(j,R)
    fields=[[d,i,a-2,a,'edgeFlange.edgeFrameCount'],[d,i,a,first,'edgeFlange.perEdgeClass'],
            [d,i,g,geom,'edgeFlange.linearFrameClass']]
    rows=[]
    for j in range(n):
        p=geom+4+j*282
        c=first if not j else p-160
        if j:
            assert value(b,c-2,'H')==0x87d6 and value(b,p-6,'H')==0x87da
            fields.extend([[d,i,c-2,c,'edgeFlange.perEdgeClass'],
                           [d,i,p-6,p-4,'edgeFlange.linearFrameClass']])
        assert b[p-4:p]==bytes(4)
        firstAtom,second=value(b,c+13,'I'),value(b,c+17,'I')
        assert firstAtom==(102 if n==1 else 101)
        assert second==(103 if n==1 else 101)
        xyz=struct.unpack_from('<15d',b,p)
        U,V,A,B,C=[xyz[k:k+3] for k in range(0,15,3)]
        assert all(abs(math.hypot(*v)-1)<1e-12 for v in (U,V))
        assert abs(sum(x*y for x,y in zip(U,V)))<1e-12
        for x,t in [(A,V),(B,U)]:
            delta=[y-z for y,z in zip(C,x)]
            length=sum(y*z for y,z in zip(delta,t))
            assert length>0 and math.dist(delta,[length*y for y in t])<1e-15
        fields.append([d,i,c+13,c+17,'edgeFlange.earlierBodyAtom'])
        fields.extend([d,i,p+24*j,p+24*(j+1),'edgeFlange.'+name] for j,name in enumerate(
           ('sideOutwardDirection','sheetOutwardDirection','inwardThicknessPoint','inwardSidePoint','earlierEdgeMidpoint')))
        rows.append(dict(start=p,header=c,atom=firstAtom,otherBodyWord=second,
                         checkLengths=[math.dist(C,A),math.dist(C,B)],xyz=[U,V,A,B,C]))
    return dict(file=f['sha'],stream=i,save=code,modifier=modifier,child=child,prior=prior,after=after,
                archivedRadius=[radius,R],fields=sorted(fields),rows=rows)


def main():
    root,maps=map(Path,sys.argv[1:3])
    data=[read(f,next(s for s in f['streams'] if s['id']==CASES[f['sha'][:8]][0])) for f in inputs(root,maps)
          if f['sha'][:8] in CASES]
    assert len(data)==len(CASES)
    if len(sys.argv)==3:
        for file in data:
            for row in file['rows']:
                del row['xyz']
    else:
        assert sys.argv[3]=='--native'
    print(json.dumps(sorted(data,key=lambda q:q['file']),separators=(',',':'),sort_keys=True))


if __name__=='__main__':
    main()
