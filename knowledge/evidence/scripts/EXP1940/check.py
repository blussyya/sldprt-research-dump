from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,struct,sys
p=Path(sys.argv[1]); code=p.read_text().split('\nprior={',1)[0]
L={};exec(compile(code,str(p),'exec'),L)
bits,num,make,evalp,classify,direct,cell,locate=[L[n] for n in ('bits','num','make_shape','evaluate','classify','direct_homogeneous','rounding_cell','locate')]
q=p.parent.parent/'EXP1899/original-proof.json'; seamraw=q.read_bytes()
assert sha256(seamraw).hexdigest()=='6c4eb4800a8a3b8d5b3045420b881db13a5d8195d486805a01a0a5d83c914f6d'
[seam]=json.loads(seamraw)
[sh,si,sj,sc,sconfig,sed,ssd]=seam['scope']
assert seam['nodes'][0]==22 and seam['axis']=='u' and seam['caseBoundsEqual']
for case in seam['results'].values():
    assert case['checks']['0 exact coefficient identity cells']==case['checks']['1 exact coefficient identity cells']==case['cells']==138
obj=json.load(open(sys.argv[2]))
scope={(h,i,j,c):(z,g,p,a,b,n,sd,ed,slots,cause) for h,i,j,c,z,g,p,a,b,n,sd,ed,slots,cause in obj['targets']}
controls={(h,i,j,c,s):set(row) for h,i,j,c,s,row in obj['controlRows']}
C=Counter(); records=[]; positives=[]
for f in json.load(sys.stdin):
    k=(f['h'][:8],f['stream'],f['frame'])
    rawshapes=dict(f['shapes'])
    for c in f['curves']:
        z,g,peers,a,b,n,sd,ed,slots,cause=scope.pop((*k,c['id']))
        assert (sd,ed)==(f['streamDigest'],f['expandedDigest']) and (z,g,peers,a,b,n)==(c['chartId'],c['dataId'],c['support'],*c['data'][:2],c['count'])
        assert c['kind']==4 and b-a==32*n
        xyz,uv=bits(c['chart']),bits(c['data'])
        assert len(xyz)==3*n and len(uv)==4*n
        for slot in slots:
            i,kind=peers[slot]; assert kind=='B_SURFACE'
            o=rawshapes[i]
            if cause=='peer':
                assert (f['h'],f['stream'],f['frame'],f['code'],f['config'],ed,sd,i)==(sh,si,sj,sc,sconfig,sed,ssd,22)
                assert [a['periodic'] for a in o['axis']]==[True,False]
                # Only the proven stored-array interpretation is enabled. No
                # cyclic control reorder, insertion or implicit out-of-range basis.
                o=dict(o,axis=[dict(a,periodic=False)for a in o['axis']])
            er,S=make(o); assert er is None
            AX=S[0]
            interval=[(a[2][a[0]],a[2][a[1]])for a in AX]
            period=interval[0][1]-interval[0][0]
            vp=interval[1][1]-interval[1][0]
            if cause=='peer':assert all(a[3]==a[4]==d for a,d in zip(AX,interval))
            rowstats=Counter()
            for row in range(n):
                if cause=='control' and row not in controls[(*k,c['id'],slot)]:continue
                R=xyz[3*row:3*row+3]; P=tuple(map(num,R));assert all(v is not None for v in P)
                U=tuple(map(num,uv[4*row+2*slot:4*row+2*slot+2]))
                other=tuple(map(num,uv[4*row+2*(1-slot):4*row+2*(1-slot)+2]))
                opts={'canonical':U}
                if cause=='peer':
                    opts['swapAxes']=U[::-1]
                    opts['wrongSupportPair']=other
                    opts['wrongSupportSwap']=other[::-1]
                    for sgn in (-1,1):
                        k1=U[0]+sgn*period if U[0] is not None else None
                        k2=U[1]+sgn*vp if U[1] is not None else None
                        opts[f'uPeriod{sgn:+}']=(k1,U[1])
                        opts[f'vWrongPeriod{sgn:+}']=(U[0],k2)
                for name,Q in opts.items():
                    if any(v is None for v in Q):tag='null';y=None
                    elif any(locate(a,v) is None for a,v in zip(AX,Q)):
                        tag='outside';y=None
                        for j,(val,d) in enumerate(zip(Q,interval)):
                            if val<d[0]:rowstats[name+' below '+'uv'[j]]+=1
                            if val>d[1]:rowstats[name+' above '+'uv'[j]]+=1
                    else:
                        y=evalp(S,*Q)
                        assert y is not None and y==evalp(S,*Q,alternate=True)==direct(S,*Q)
                        tag=classify(y,P,R)
                        if tag=='miss' and name=='canonical':
                            misses=sum(not cell(x,b) for x,b in zip(y,R))
                            assert misses
                            rowstats['canonical '+str(misses)+' XYZ components outside rounding cells']+=1
                    if name=='canonical' and cause=='control':assert tag=='rounded'
                    rowstats[name+' '+tag]+=1
                    if tag in ('exact','rounded'):
                        if tag=='rounded':assert all(cell(x,b) for x,b in zip(y,R))
                        positives.append([*k,c['id'],i,slot,row,name,tag,cause])
            for q,v in rowstats.items():C[cause+' '+q]+=v
            if cause=='peer':records.append([*k,c['id'],i,n,rowstats])
assert not scope and sum(r[-2]for r in records)==88 and C['control canonical rounded']==39
print(json.dumps({'seamProofSHA256':sha256(seamraw).hexdigest(),'counts':C,'records':records,'positives':positives},sort_keys=True,separators=(',',':')))
