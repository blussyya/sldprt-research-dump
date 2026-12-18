"""EXP-861. Read the fillet's body records and named result faces."""
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{k}') for k in (837,790)]
from read_versioned_split_selections import candidates,features_tag,inputs
from verify_template_radii import read_parameter

KEY='3edbf01444b9e0819f78c9c6b2872241da0efdae4b26cd0fef24f87fd19c11d8'
OWN=769
STAMP=0x67b6d194
CUT=745
CSTAMP=0x67b6cecf
HEAD=bytes.fromhex('11823280020000000000008c0000008c000000')
SENT=bytes.fromhex('7dc39425ad49b254')*2


def read(f):
    assert f['version']==16000
    s=f['streams'][9]
    assert s['type']=='Config-N-ResolvedFeatures'
    b=s['data']
    assert [x for x in candidates(b,features_tag(b)) if x[0] in (498806,503262,524832)]==[
        (498806,498850,CUT,'Cut-Extrude16'),(503262,503294,OWN,'Fillet3'),(524832,524864,774,'Fillet4')]
    fields=[]
    def emit(a,z,k):
        fields.append([KEY[:8],s['id'],a,z,'filletBodyList.'+k])
    def u32(a):
        return struct.unpack_from('<I',b,a)[0]
    def triple(a):
        return struct.unpack_from('<3I',b,a)
    assert b[507021:507025]==bytes.fromhex('a6800f00')
    assert b[509245:509257]==bytes.fromhex('a6800000')*3
    emit(507023,507025,'bodyRecordCount')
    rows=[]
    tag=None
    for j in range(15):
        a=507025+148*j
        assert b[a:a+19]==HEAD
        assert b[a+47:a+63]==b'\xff'*16
        assert u32(a+11)==u32(a+15)==140
        mask=b[a:a+84]+b[a+88:a+148]
        tag=mask if tag is None else tag
        assert mask==tag
        rows.append([a,u32(a+84)])
        emit(a,a+11,'unknownBodyRecordPrefix')
        emit(a+11,a+19,'repeatedBodyAtom')
        emit(a+19,a+148,'unknownBodyRecordTail')
    assert [x[1] for x in rows]==list(range(10592,10465,-9))
    old=[]
    for j in range(15):
        a=504321+20*j
        assert b[a-8:a]==bytes.fromhex('4580b6283b803e00')
        assert triple(a)==(OWN,STAMP,j+1)
        old.append([a,j+1])
        emit(a,a+12,'namedResultFace')
    out=[]
    for j in range(15):
        a=511390+578*j
        assert b[a-26:a-10]==SENT
        assert b[a-8:a]==bytes.fromhex('458000003b803e00')
        owner,stamp,key=triple(a)
        assert (owner,stamp)==(OWN,STAMP)
        choices=[]
        for z in range(a+12,a+578-20):
            tag,c,ref,doc=struct.unpack_from('<4H',b,z)
            if tag not in (0x8039,0x8042,0x81bb) or (c,ref,doc)!=(0,0x803b,62):
                continue
            f,stamp,k=triple(z+8)
            choices.append([z+8,tag,f,stamp,k])
        by={t:[r for r in choices if r[1]==t] for t in (0x8039,0x8042,0x81bb)}
        W=by[0x8039];C=by[0x8042];other=by[0x81bb]
        assert len(W)==4 and all(w[2:4]==[CUT,CSTAMP] for w in W)
        assert [x[4] for x in W[:2]]==[x[4] for x in reversed(W[2:])]
        assert len(C)==2 and C[0][2:]==C[1][2:] and C[0][2:4]==[CUT,CSTAMP] and C[0][4] in (0,1)
        assert len(other)==2 and other[0][2:]==other[1][2:]
        for w in W+C:
            emit(w[0],w[0]+12,'mirroredSupportName')
        emit(a,a+12,'mirroredResultFace')
        out.append(dict(address=a,key=key,walls=[x[4] for x in W[:2]],cap=C[0][4],unresolvedName=other[0][2:]))
    assert sorted(r['key'] for r in out)==list(range(1,16))
    q,r=read_parameter(b,509946,'D1')
    assert q==509978 and r==.002
    emit(q,q+8,'filletRadius')
    return dict(file=KEY,source=745,feature=769,stream=s['id'],bodyAtom=140,
                stamp=STAMP,sourceStamp=CSTAMP,records=rows,declared=old,permuted=out,radius=r,fields=fields)


if __name__=='__main__':
    root,maps=map(Path,sys.argv[1:])
    f,=[f for f in inputs(root,maps) if f['sha']==KEY]
    print(json.dumps(read(f),separators=(',',':')))
