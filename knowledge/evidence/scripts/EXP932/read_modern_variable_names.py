"""EXP-932. Walk the named edge and vertex records in the later variable fillet."""
import json
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP930'))
from read_variable_section_lists import measure, inputs, EDGE_DIM, VERT_DIM

TAGSET={0x813a,0x81d7,0x8506}
SENTINELS=bytes.fromhex('7dc39425ad49b2547dc39425ad49b2540000')


def names(b,p,n):
    assert struct.unpack_from('<I',b,p+8)[0]==n and b.startswith(SENTINELS,p+20)
    if n==4:
        assert struct.unpack_from('<II',b,p)==(1,0)
    else:
        assert b[p:p+8]==b'\xff'*8
    a=p+38
    out=[]
    for _ in range(n):
        kind,doc,feature,stamp,role=struct.unpack_from('<5I',b,a)
        assert kind in TAGSET and doc==0x013f813c
        end=a+20
        if kind==0x813a:
            assert b[end:end+4]==bytes(4)
            end+=4
        elif kind==0x81d7:
            assert b[end:end+8]==b'\xff'*4+bytes(4)
            end+=8
        out.append(dict(tag=kind,scopeWord=doc,source=feature,stamp=stamp,role=role,start=a,end=end))
        a=end
    return a,out


def read(root,maps):
    Q,=[q for q in measure(root,maps)['records']if q['file'].startswith('2f121983')and q['feature']==755]
    b=next(s['data']for f in inputs(root,maps)if f['sha']==Q['file']for s in f['streams']if s['id']==Q['stream'])
    edge,ne=Q['edgeListWithCount']
    vert,nv=Q['vertexListWithCount']
    assert (ne,nv)==(2,4)
    a=edge+4
    data=[]
    for i in range(ne):
        size=len(EDGE_DIM)if i==0 else 2
        if i==0:
            assert b.startswith(EDGE_DIM,a)
        else:
            assert 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff
        q=a+size
        atom, other=struct.unpack_from('<II',b,q+11)
        assert (atom,other)==(162,143)
        z,H=names(b,q+86,4)
        data.append(dict(record=a,body=q,atom=atom,companion=other,prefix=q+86,fields=H,
                         savedWord=struct.unpack_from('<I',b,q+102)[0],end=z+86))
        a=z+86
    assert a==vert and b.startswith(VERT_DIM,vert+4)
    vertices=[]
    for x in Q['sections']:
        p=x['valueAt']+1147
        k=p-2-1-79-2
        assert struct.unpack_from('<H',b,k+2)[0]==2 and b[p-3]==0
        atom,other=struct.unpack_from('<II',b,k+2+7)
        assert (atom,other)==(0,0)
        z,H=names(b,p,3)
        vertices.append(dict(name=x['name'],valueAt=x['valueAt'],centreAt=x['centreAt'],centre=x['centre'],
                             radius=x['radius'],body=k+2,atom=atom,companion=other,prefix=p,
                             savedWord=struct.unpack_from('<I',b,p+16)[0],fields=H,nameEnd=z))
    return dict(file=Q['file'],stream=Q['stream'],owner=Q['feature'],bodyAtom=data[0]['atom'],
                edgeList=edge,vertexList=vert,edges=data,vertices=vertices)


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:]))))
