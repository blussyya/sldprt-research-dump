from collections import defaultdict
import json,sys
proof,scope=map(lambda x:json.load(open(x)),sys.argv[1:3])
old={(h,i,c,a,z) for h,c,i,a,z in scope['rows']}
assert len(old)==122 and sum(z-a for h,i,c,a,z in old)==41044
D=defaultdict(list); full={}
for h,i,c,config,a,z,x,y,dig,r,n,lits,index,shifts,good in proof['rows']:
    assert (h,i,c,a,z) in old
    if not good:continue
    assert c==r and config==0 and len(index)==1 and not any(shifts)
    assert a<=x<x+32<=y<y+32<=z
    full.setdefault(h[:8],h)
    assert full[h[:8]]==h
    for at in (x,y):
        D[h[:8],i].extend([[at,at+24,'releaseBox.literalCentreCopyMetresLE64',1908,'outside'],
                          [at+24,at+32,'releaseBox.literalDiagonalCopyMetresLE64',1908,'outside']])
groups=[]
for (h,i),spans in sorted(D.items()):
    spans.sort()
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    groups.append([h,i,None,spans])
assert len(groups)==2 and sum(b-a for _,_,_,ss in groups for a,b,*_ in ss)==192
print(json.dumps(groups,separators=(',',':')))
