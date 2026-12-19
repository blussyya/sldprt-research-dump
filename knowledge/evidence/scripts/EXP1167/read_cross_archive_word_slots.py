"""Read the four bytes between independently checked naming rows."""
from collections import Counter,defaultdict
from itertools import accumulate
from pathlib import Path
import gzip,json,struct,sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

root,maps,ranges=map(Path,sys.argv[1:])
jobs={}
for h,i,c,k,steps,ids,anchors in json.loads(gzip.decompress(ranges.read_bytes())):
    anchored={q:a for a,q in anchors}
    nodes={q-4:ident for q,ident in zip(accumulate(steps),ids)}
    jobs[h,i]=(c,k,[(q,ident,anchored[q])for q,ident in nodes.items()
                    if q in anchored and q+20 in anchored and anchored[q]==anchored[q+20]])
out=[];counts=defaultdict(Counter)
for f in inputs(root,maps):
    h=f['sha']
    for s in f['streams']:
        i,b=s['id'],s['data']
        if not (item:=jobs.pop((h,i),None)):continue
        c,k,T=item
        for a,aOwner,frame in T:
            tag,ctx,fr,doc,owner,stamp=struct.unpack_from('<4H2I',b,a)
            assert aOwner==owner
            p=a+16
            value=struct.unpack_from('<i',b,p)[0]
            V=counts[k]
            V['bounded']+=1
            V['zero']+=value==0
            V['negative']+=value<0
            V['nonzeroPositiveSmall']+=0<value<8192
            r=[[struct.unpack_from('<i',b,p+q)[0]]for q in (-4,-2,0,2,4)]
            out.append(dict(file=h,code=c,stream=i,kind=k,className='untypedShortTopologyName',at=a,
                            body=a+2,keyAt=p,outsideEnds=p+4,afterLabel='crossArchiveNaming.namingRowTag',
                            frame=frame,words=r,shortClass=tag,context=ctx,fr=fr,doc=doc,owner=owner,stamp=stamp))
assert not jobs
print(json.dumps(dict(rows=sorted(out,key=lambda q:(q['file'],q['stream'],q['at'])),counts=counts),separators=(',',':')))
