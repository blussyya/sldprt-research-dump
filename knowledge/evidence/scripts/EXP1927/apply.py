"""Verify the three angular witnesses and preserve prior companion labels."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

here=Path(__file__).resolve().parent
root,out=map(Path,sys.argv[1:])
prior=root/'EXP1902'
get=lambda f:json.loads(f.read_bytes())
raw=lzma.decompress((prior/'residual.ndjson.xz').read_bytes())
old=get(prior/'summary.json')
assert sha256(raw).hexdigest()==old['residualSHA256']=='9c61b88d48bd73a2e87caeb3f2411a195fa4922d573228a1f66db64a45734845'
proof=get(here/'competition.json')
wanted=[(7,0,9772),(9,0,9836),(24,0,10316),(24,1,10324)]
assert [tuple(x[:3]) for x in proof]==wanted
assert all(m and not alt and all(q[-1] for q in m) for _,_,_,_,m,alt in proof)
prior_ranges=json.loads(lzma.decompress((root/'EXP1806/delta.json.xz').read_bytes()))
K=('3c4752f1',0,1);h8,i,j=K
[a,z,tag,oldexp,oldfmt]=next(r for h,s,f,rs in prior_ranges if (h[:8],s,f)==K for r in rs if r[0]<=10324<10332<=r[1])
assert (a,z,tag,oldexp,oldfmt)==(10324,10332,'compactIntersectionAxisSlot0.roundedSample',1806,'plain')
scope=get(root/'EXP1885/scope.json')
[v]=[t for t in scope['targets'] if tuple(t[:4])==(*K,335)]
h8,i,j,c,chartId,dataId,surfaces,start,end,n,sd,ed,slots,cause=v
assert (start,end,n)==(9548,10348,25) and surfaces==[[324,'CYLINDER'],[304,'CYLINDER']]
print('One earlier axial witness stays unchanged.',file=sys.stderr)
emit=[[a,a+8,'compactIntersectionAngleSlot0.projectedFrameRoundedSample',1927,'plain'] for row,k,a in wanted if k==0]
delta=[[h8,i,j,emit]]
assert delta==get(here/'delta.json')
frames=[]
visits=0
atlas=Counter()
with out.open('x') as f:
    for h,s,o,rs in map(json.loads,raw.splitlines()):
        before,after=[],[]
        for a,z,name,kind in rs:
            before.append((a,z))
            local=[(p,q) for p,q,*_ in emit if a<=p<q<=z] if (h[:8],s,o)==K else []
            if local:
                assert (name,kind)==('INTERSECTION_DATA.values','f')
                assert start<=a<z<=end
            x=a
            for p,q in local:
                if x<p:after.append([x,p,name,kind])
                x=q;visits+=1
            if x<z:after.append([x,z,name,kind])
        assert len(before)==len(set(before)) and all(a[1]<=b[0] for a,b in zip(before,before[1:]))
        assert not any(a<=10324<10332<=z for a,z,*_ in after) if (h[:8],s,o)==K else True
        for a,z,name,kind in after:atlas[name+'|'+kind]+=z-a
        f.write(json.dumps([h,s,o,after],separators=(',',':'))+'\n')
        frames.append((h,s,o))
assert len(set(frames))==old['frameCount']==289 and visits==3
assert sum(atlas.values())==old['remaining']-24 and atlas['INTERSECTION_DATA.values|f']==71312-24
print(json.dumps(dict(previous=89814,remaining=sum(atlas.values()),added=24,frameCount=len(frames),
    previousSHA256=old['residualSHA256'],residualSHA256=sha256(out.read_bytes()).hexdigest(),remainingByDeclaredField=atlas),
    separators=(',',':'),sort_keys=True))
