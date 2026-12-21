"""Remove only newly identified ordered knot-type bytes from the fixed ledger."""
from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_right
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
prior=p/'EXP1929'
b=lzma.decompress((prior/'residual.ndjson.xz').read_bytes())
base=json.loads((prior/'counts.json').read_bytes())
assert sha256(b).hexdigest()==base['residualSHA256']=='b9fcefab2d0cbaa165176ce60447bcada88c9a264511c6889db256e11780da06'
assert base['remaining']==89782 and base['frameCount']==289
delta=lzma.decompress((here/'delta.json.xz').read_bytes())
assert sha256(delta).hexdigest()=='5d79a6383c23511f93353fb9a669c879fae266459e03cd6e34216c7bb6862a49'
proposals={}
for h,i,j,ss in json.loads(delta):
    k=(h,i,j)
    assert k not in proposals
    assert all(x[1]<=y[0] for x,y in zip(ss,ss[1:]))
    proposals[k]=ss
kinds={'localNurbsSurface.uKnotTypeCode':'NURBS_SURF.u_knot_type',
       'localNurbsSurface.vKnotTypeCode':'NURBS_SURF.v_knot_type'}
count=Counter();left=Counter();frames=0
with out.open('x') as f:
    for h,i,j,ranges in map(json.loads,b.splitlines()):
        frames+=1
        intervals=[x[0] for x in ranges]
        hit=defaultdict(list)
        for a,z,label,exp,old in proposals.pop((h[:8],i,j),[]):
            w=bisect_right(intervals,a)-1
            assert w>=0 and z==a+1 and ranges[w][0]<=a<z<=ranges[w][1]
            assert ranges[w][2:]==[kinds[label],'u'] and exp==1933 and old=='plain'
            hit[w].append((a,z));count[kinds[label]]+=1
        new=[]
        for w,(a,z,k,t) in enumerate(ranges):
            u=a
            for x,y in hit[w]:
                if u<x:new.append([u,x,k,t])
                u=y
            if u<z:new.append([u,z,k,t])
        for a,z,k,t in new:left[k+'|'+t]+=z-a
        f.write(json.dumps([h,i,j,new],separators=(',',':'))+'\n')
assert not proposals and count=={k:843 for k in kinds.values()}
assert frames==289 and sum(left.values())==88096
print(json.dumps(dict(prior=base['remaining'],remaining=88096,added=sum(count.values()),frameCount=frames,
    addedByDeclaredField=count,remainingByDeclaredField=left,priorSHA256=base['residualSHA256'],
    residualSHA256=sha256(out.read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))
