"""EXP-925. Walk the three names in each variable fillet vertex reference."""
from pathlib import Path
import json
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP924'))
from read_variable_fillets import variable,inputs

PREFIX=bytes.fromhex('ffffffffffffffff0300000000020000000000007dc39425ad49b2547dc39425ad49b2540000')
WRAPPER=bytes.fromhex('ffff01000e00')+b'moCompVertex_c'
VERTEX=bytes.fromhex('ffff01000d00')+b'moVertexRef_c'
KIND={0x8d55:40,0x8405:83,0x83f7:72}


def read(root,maps):
    V=variable(root,maps)
    file=next(q for q in inputs(root,maps)if q['sha']==V['file'])
    b=next(s['data']for s in file['streams']if s['id']==V['stream'])
    first=V['rows'][0]['valueAt']+1078
    comp=first-len(VERTEX)-1-43-2-len(WRAPPER)
    assert b.startswith(WRAPPER,comp) and b.startswith(VERTEX,first-len(VERTEX))
    component_tag=struct.unpack_from('<H',b,comp+len(WRAPPER))[0]
    rows=[]
    atoms=set()
    for i,q in enumerate(V['rows']):
        name=q['name']
        p=q['valueAt']+(1078 if i==0 else 971 if i==1 else 1043)
        assert V['scope'][0]<p<V['scope'][1] and b.startswith(PREFIX,p)
        assert not b.startswith(PREFIX,p-2) and not b.startswith(PREFIX,p+2)
        vtag=p-(len(VERTEX)if i==0 else 2)
        ctxt=vtag-1-43-2
        head=ctxt if i==0 else ctxt-2
        if i==0:
            assert ctxt==comp+len(WRAPPER)
        else:
            assert struct.unpack_from('<H',b,head)[0]==0x963d
            assert struct.unpack_from('<H',b,vtag)[0]==0x9640
        assert struct.unpack_from('<HH',b,ctxt)==(component_tag,2) and b[vtag-1]==0
        body=ctxt+2
        atom,repeat=struct.unpack_from('<II',b,body+7)
        assert atom==repeat and atom>0
        atoms.add(atom)
        a=p+38
        claims=[]
        for n in range(3):
            k,doc,owner,stamp,slot=struct.unpack_from('<5I',b,a)
            assert k in KIND and doc==0x03f683f4
            end=a+20
            if k==0x8405:
                assert b[end:end+8]==b'\xff'*4+bytes(4)
                end+=8
            elif k==0x8d55:
                assert b[end:end+4]==bytes(4)
                end+=4
            elif n<2:
                if struct.unpack_from('<I',b,end)[0]not in KIND:
                    assert b[end:end+4]==bytes(4)
                    end+=4
            claims.append(dict(raw=k,kind=KIND[k],owner=owner,stamp=stamp,slot=slot,start=a,end=end,doc=doc))
            a=end
        assert len({(x['kind'],x['owner'],x['stamp'],x['slot'])for x in claims})==3
        rows.append(dict(name=name,valueAt=q['valueAt'],wrapper=[head,ctxt,vtag,p],prefixEnd=p+38,
                         consumed=a,bodyAtomAt=body+7,repeatedBodyWordAt=body+11,claims=claims))
    assert len(rows)==10
    atom,=atoms
    return dict(file=V['file'],stream=V['stream'],owner=V['owner'],bodyAtom=atom,records=rows)


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:]))))
