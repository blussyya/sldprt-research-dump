from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys
p=Path(sys.argv[1]); code=p.read_text().split('\nprior={',1)[0]
lib={};exec(compile(code,str(p),'exec'),lib)
bits,num,make,evalp,classify,direct,cell=[lib[n] for n in ('bits','num','make_shape','evaluate','classify','direct_homogeneous','rounding_cell')]
scope={(h,i,j,c):(z,g,p,a,b,n,sd,ed,slots,cause) for h,i,j,c,z,g,p,a,b,n,sd,ed,slots,cause in json.load(open(sys.argv[2]))['targets']}
counts=Counter();out=[]
for f in json.load(sys.stdin):
    k=(f['h'][:8],f['stream'],f['frame'])
    shapes={i:make(x) for i,x in f['shapes']}
    for c in f['curves']:
        z,g,peers,a,b,n,sd,ed,slots,cause=scope.pop((*k,c['id']))
        assert (sd,ed)==(f['streamDigest'],f['expandedDigest']) and (z,g,peers,a,b,n)==(c['chartId'],c['dataId'],c['support'],*c['data'][:2],c['count'])
        assert c['kind']==4 and b-a==32*n
        xyz,values=bits(c['chart']),bits(c['data'])
        assert len(xyz)==3*n and len(values)==4*n
        for s in slots:
            i,kind=peers[s]
            counts[cause+' '+kind+' uses']+=1
            if kind!='B_SURFACE':continue
            error,shape=shapes[i]; C=Counter()
            if error:C[error]+=n
            else:
                for row in range(n):
                    raw=xyz[3*row:3*row+3]
                    X=tuple(map(num,raw))
                    assert all(x is not None for x in X)
                    q=tuple(map(num,values[4*row+2*s:4*row+2*s+2]))
                    r=tuple(map(num,values[4*row+2*(1-s):4*row+2*(1-s)+2]))
                    for name,param in [('ordered',q),('swapped',q[::-1]),('otherPair',r),('otherPairSwapped',r[::-1])]:
                        nully=any(x is None for x in param)
                        if nully:y=None
                        else:y=evalp(shape,*param)
                        state=classify(y,X,raw) or ('null' if nully else 'outside')
                        C[name+' '+state]+=1
                        if y is not None and name=='ordered':assert y==evalp(shape,*param,alternate=True)==direct(shape,*param)
                        if state in ('exact','rounded'):
                            assert all(cell(x,w) for x,w in zip(y,raw))
                            out.append([*k,c['id'],i,s,row,name,state])
            for t,count in C.items():counts[cause+' '+t]+=count
assert not scope
print(json.dumps({'counts':counts,'positives':out},sort_keys=True,separators=(',',':')))
