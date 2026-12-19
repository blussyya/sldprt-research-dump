"""Read short cap and side names only after their class and document slot resolve."""
import json
import lzma
from pathlib import Path
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B/'EXP183'))
from arrays import inputs
FACE = {'moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c'}


def main(root, maps, source):
    preload = {(d, int(n.rsplit('Config-',1)[1])): (end,dict(classes))
               for d,n,end,classes in json.loads(source.read_text())['rows']}
    docFile = B/'EXP781'/'verified-preloaded-contexts.json.xz'
    docs = json.loads(lzma.decompress(docFile.read_bytes()))['rows']
    D = {(r[0],r[2]):r for r in docs if r[0]=='c613782b'}
    rows = []
    for f in inputs(root,maps):
        h=f['sha']
        if h[:8]!='c613782b':
            continue
        for s in f['streams']:
            i=s['id']
            d=D.pop((h[:8],i),None)
            if d is None:
                continue
            slot=d[6]
            end,classes=preload[h[:8],d[5]]
            assert slot<end<=d[4]
            tag, = [j|0x8000 for j,label in classes.items() if label=='moFR_c']
            kinds = {j|0x8000:label for j,label in classes.items() if label in FACE}
            assert len(kinds)==2
            b=s['data']
            for pos in d[13]:
                a=pos-4
                if a<0 or a+28>len(b):
                    continue
                cls,ctx,fr,doc,owner,stamp,*keys=struct.unpack_from('<4H2I3i',b,a)
                assert fr==tag and doc==slot
                if ctx==0 and cls in kinds:
                    rows.append(dict(file=h,stream=i,code=f['version'],at=a,end=a+28,
                                     family=kinds[cls],owner=owner,stamp=stamp,keys=keys))
    assert not D
    print(json.dumps(rows,sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
