from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,struct,sys
p=Path(sys.argv[1]); code=p.read_text().split('\nprior={',1)[0]
lib={};exec(compile(code,str(p),'exec'),lib)
bits,num,make,evalp,classify,direct,cell=[lib[n] for n in ('bits','num','make_shape','evaluate','classify','direct_homogeneous','rounding_cell')]
obj=json.load(open(sys.argv[2]))
scope={(h,i,j,c):(z,g,p,a,b,n,sd,ed,slots,cause) for h,i,j,c,z,g,p,a,b,n,sd,ed,slots,cause in obj['targets']}
controls={(h,i,j,c,s):set(row) for h,i,j,c,s,row in obj['controlRows']}
counts=Counter();hits=[];align=[]
for f in json.load(sys.stdin):
    k=(f['h'][:8],f['stream'],f['frame']); shapes={i:make(x) for i,x in f['shapes']}
    for c in f['curves']:
        z,g,peers,a,b,n,sd,ed,slots,cause=scope.pop((*k,c['id']))
        assert (sd,ed)==(f['streamDigest'],f['expandedDigest']) and (z,g,peers,a,b,n)==(c['chartId'],c['dataId'],c['support'],*c['data'][:2],c['count'])
        assert c['kind']==4 and b-a==32*n
        xyz,uv=bits(c['chart']),bits(c['data'])
        assert len(xyz)==3*n and len(uv)==4*n
        observations=[tuple(xyz[3*r:3*r+3]) for r in range(n)]
        coords=[tuple(map(num,r)) for r in observations]
        assert all(all(q is not None for q in r) for r in coords)
        for s in slots:
            i,kind=peers[s]
            if kind!='B_SURFACE':continue
            counts[cause+' support uses']+=1
            error,shape=shapes[i]
            if error:
                counts[cause+' '+error]+=n
                assert cause!='control';continue
            maps=[]; admitted=[]
            for row in range(n):
                expected=controls.get((*k,c['id'],s),())
                if cause=='control' and row not in expected:continue
                u,v=map(num,uv[4*row+2*s:4*row+2*s+2])
                y=None if u is None or v is None else evalp(shape,u,v)
                if y is None:
                    counts[cause+' '+('null' if u is None or v is None else 'outsideDomain')]+=1
                    assert cause!='control';continue
                assert y==evalp(shape,u,v,alternate=True)==direct(shape,u,v)
                admitted.append(row)
                primary=tuple(struct.pack('>d',float(v)) for v in y)
                for dest in range(n):
                    label='diagonal' if row==dest else 'offDiagonal'
                    found='exact' if y==coords[dest] else 'rounded' if primary==observations[dest] else 'miss'
                    counts[cause+' '+label+' '+found]+=1
                    if cause=='control' and row==dest:assert found=='rounded'
                    if found in ('exact','rounded'):
                        if found=='rounded':assert all(cell(v,b) for v,b in zip(y,observations[dest]))
                        hits.append([*k,c['id'],s,row,dest,found,cause])
                        maps.append((row,dest))
            if cause=='control':assert set(admitted)==expected
            # A shift or reversal must explain every admitted row, have distinct
            # target sample words and include at least two truly off-diagonal links.
            opts=Counter((sg,b-sg*a)for a,b in maps for sg in (1,-1))
            for (sg,shift),count in sorted(opts.items()):
                target=[sg*r+shift for r in admitted]
                if (count==len(admitted) and sum(a!=b for a,b in zip(admitted,target))>=2
                    and len({observations[b] for b in target})==len(target)):
                    align.append([*k,c['id'],s,sg,shift,len(admitted),cause])
assert not scope and counts['control diagonal rounded']==39
print(json.dumps({'counts':counts,'positivePairs':hits,'nontrivialWholeAlignments':align},sort_keys=True,separators=(',',':')))
