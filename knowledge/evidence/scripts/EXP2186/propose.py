import json,sys
G={(h,i,a,z):(l,r,n)for h,i,c,a,z,l,r,n,k in json.load(open(sys.argv[1]))['rows']}
out=[]
for h,i,c,a,z,t,p in json.load(open(sys.argv[2]))['rows']:
    l,r,n=G.pop((h,i,a,z))
    assert (l,r)==('feature.tail','view.declaration')
    start,x,y,end,count=p
    assert a<=start<x==start+47<y==x+4<end<z<=n
    assert t['emptyName']==t['fencedTail']==1 and not t['shiftedTail']
    out.append([h,i,x,y,'configEnvironmentTail.emptyCString','outside',a,z,l,r])
assert not G and len(out)==95 and sum(y-x for h,i,x,y,*_ in out)==380
print(json.dumps(sorted(out),separators=(',',':')))
