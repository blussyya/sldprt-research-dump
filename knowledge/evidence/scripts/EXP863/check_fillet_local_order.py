"""EXP-863. Bind local fillet words to earlier typed names and the verified native edges."""
from pathlib import Path
import json
import subprocess
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/'EXP861')]
from read_fillet_body_slots import KEY,SENT,inputs,read

TYPES=(0x8039,0x8042,0x81bb)


def names(b,start,end):
    out=[]
    for p in range(start,end-20):
        tag,ctx,ref,doc,owner,stamp,key=struct.unpack_from('<4H3I',b,p)
        if not (tag in TYPES and (ctx,ref,doc)==(0,0x803b,62) and 0x60000000<=stamp<0x70000000):
            continue
        out.append((p,(tag,owner,stamp,key)))
    return out


def main(root,maps,reader):
    f,=[q for q in inputs(root,maps) if q['sha']==KEY]
    a=read(f)
    b=f['streams'][a['stream']]['data']
    d1=Path(__file__).resolve().parents[1]/'EXP861'/'check_atom_fillet_history.cjs'
    native=json.loads(subprocess.check_output(['node',str(d1),str(root),str(maps),str(reader)],text=True))
    J={q['slot']:q for q in native['selected']}
    assert len(J)==15
    later={}
    for row in a['permuted']:
        p=row['address']
        group=names(b,p+12,p+578-20)
        assert len(group)==8
        index=u32(b,p-30)
        assert index==745638+30*row['key']
        later[row['key']]=(group[:4],index)
    earlier=[]
    for j in range(15):
        p=504637+160*j
        assert b[p:p+16]==SENT
        assert b[p-22:p-4]==bytes.fromhex('148201000000000000000400000000020000')
        group=names(b,p+16,p+138)
        assert len(group)==4
        earlier.append((p,group))
    assert struct.unpack_from('<H',b,504613)==(15,)
    by_signature=lambda ns:tuple(sorted(r[1] for r in ns))
    wrong=0
    out=[]
    fields=[]
    for j,((src,group),(body,key)) in enumerate(zip(earlier,reversed(a['records']))):
        found=[k for k,(names_R,_) in later.items() if by_signature(group)==by_signature(names_R)]
        assert found==[j+1]
        slot,=found
        assert key==10466+(slot-1)*9
        assert all(struct.unpack_from('<H',b,body+84+k)[0]!=key for k in (-2,2))
        assert struct.unpack_from('<H',b,body+84)==(key,) and b[body+86:body+88]==bytes(2)
        assert all(x[1][0]==0x8039 for x in group[:2])
        assert [g[1][3] for g in reversed(group[:2])]==next(q['walls'] for q in a['permuted'] if q['key']==slot)
        ord0=a['records'][j][1]
        wrong+=ord0!=key
        out.append(dict(slot=slot,word=key,sourceOffset=src,bodySlotOffset=body,
                        namedResultWord=later[slot][1],edge=J[slot]['earlierEdge'],face=J[slot]['face']))
        fields.append([KEY[:8],a['stream'],body+84,body+86,'filletBodyList.localPredecessorReference'])
    assert wrong==14 and all(k<=10592 for k in (r['word'] for r in out))
    assert [r['word'] for r in out]==list(range(10466,10593,1+2*len(earlier[0][1])))
    print(json.dumps(dict(file=KEY,bodyAtom=a['bodyAtom'],wrongStoredOrder=wrong,rows=out,fields=fields),separators=(',',':')))


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
