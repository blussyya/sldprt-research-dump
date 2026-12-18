"""EXP-926. Walk the counted legacy edge dimensions and their four face names."""
from pathlib import Path
import json
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP925'))
from read_variable_vertex_claims import read, inputs, KIND

E=b'\xff\xff\x01\x00\x0b\x00moEdgeDim_c'
V=b'\xff\xff\x01\x00\x0b\x00moVertDim_c'


def main(root,maps):
    R=read(root,maps)
    f=next(q for q in inputs(root,maps)if q['sha']==R['file'])
    b=next(s['data']for s in f['streams']if s['id']==R['stream'])
    radius=R['records'][0]['valueAt']
    class_at=b.index(E,radius-5000,radius)
    list_at=class_at-4
    tag,count=struct.unpack_from('<HH',b,list_at)
    assert (tag,count)==(0x8008,5)
    rows=[]
    a=class_at
    for i in range(count):
        if i==0:
            assert b.startswith(E,a)
            body=a+len(E)
        else:
            assert struct.unpack_from('<H',b,a)[0]==0x95f7
            body=a+2
        atom,repeat=struct.unpack_from('<II',b,body+11)
        assert atom==repeat==R['bodyAtom']
        t=body+88
        names=[]
        for j in range(4):
            code,u,feature,stamp,role=struct.unpack_from('<5I',b,t)
            assert code in KIND and u==0x03f683f4
            end=t+20
            if code==0x8405:
                assert b[end:end+8]==b'\xff'*4+bytes(4)
                end+=8
            elif code==0x8d55:
                assert b[end:end+4]==bytes(4)
                end+=4
            names.append(dict(type=code,kind=KIND[code],owner=feature,stamp=stamp,role=role,
                              scopeWord=u,start=t,end=end))
            t=end
        assert len({(q['kind'],q['owner'],q['stamp'],q['role'])for q in names})==4
        rows.append(dict(index=i,record=a,body=body,names=names,nameListEnd=t,end=t+74))
        a=t+74
    child_tag,children=struct.unpack_from('<HH',b,a)
    assert (child_tag,children)==(tag,10) and b.startswith(V,a+4)
    assert radius==a+4+len(V)+503
    return dict(file=R['file'],stream=R['stream'],owner=R['owner'],bodyAtom=R['bodyAtom'],
                edgeList=list_at,vertexList=a,vertexCount=children,edges=rows)


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:]))))
