from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json,lzma,struct,sys
from math import inf,nextafter

p=Path(sys.argv[1]); mode=sys.argv[2]
src=json.loads(lzma.open(p/'EXP1776/proof.ndjson.xz').read().splitlines()[mode=='net'])
base=json.load(lzma.open(p/'EXP1786'/('net-proof.json.xz' if mode=='net' else 'proof.json.xz')))
rows=json.load(sys.stdin)
expected={(h,i,j,d):r for h,i,j,d,r in base}
C=defaultdict(Counter); counts=Counter(); result=[]; rounded=[]
assert len(rows)==len(src)
for a,b in zip(rows,src,strict=True):
    c=a.pop('codes'); assert a==b and len(c)==2*len(b['associations'])
    if not c:continue
    frame=[a['h'],a['stream'],a['frame'],a['expandedDigest']]
    prev=expected.pop(tuple(frame))
    for r,old in zip(c,prev,strict=True):
        x=r.pop('detail');assert r==old
        raw=bytes.fromhex(x['K']); k=tuple(Q(v)for v, in struct.iter_unpack('>d',raw)); M=x['M']
        d,n=x['p'],x['n']
        assert len(k)==len(M) and len(k)>=2 and all(a<b for a,b in zip(k,k[1:])) and all(0<m<=d+1 for m in M)
        K=tuple(v for v,m in zip(k,M)for _ in range(m))
        assert len(K)==n+d+1
        D=K[d],K[n]; assert D[0]<D[1]
        step=tuple(b-a for a,b in zip(k,k[1:]))
        even=len(set(step))==1
        assert r['uniform']==even
        clamped=M[0]==M[-1]==d+1; assert clamped==r['clamped']
        simple=all(m==1 for m in M[1:-1]); assert simple==r['simple']
        bez=all(m==d for m in M[1:-1]); assert bez==r['degreeMultiplicity']
        uniform=even and all(m==1 for m in M)
        quasi=clamped and simple and even
        piB=len(M)>2 and bez
        inside_k=sorted({v for v in K if D[0]<=v<=D[1]})
        inside_equal=len({b-a for a,b in zip(inside_k,inside_k[1:])})==1
        status=[]
        for q,z in zip(('original','extended'),x['layout']):
            if any(v is None for v in z):rel='null'
            else:
                v,w=map(Q,z)
                rel='nonincreasing' if v>=w else 'equal' if (v,w)==D else 'inside' if D[0]<=v<w<=D[1] else 'outside'
            status.append(rel)
        t=C[r['code']]; t['axes']+=1
        for desc,truth in [('distinct equal spacing',even),('domain equal spacing',inside_equal),('all simple and equal',uniform),
            ('quasi-uniform exact',quasi),('clamped',clamped),('piecewise-degree interior nonvacuous',piB),
            ('no interior',len(M)==2),('periodic',r['periodic']),('closed',r['closed'])]:t[desc]+=truth
        for name,rel in zip(('original','extended'),status):t[name+' interval '+rel]+=1
        wr=[]
        if r['periodic']:
            delta=n-d; period=D[1]-D[0]
            wr=[sum(K[j+delta]-K[j]==period for j in range(len(K)-delta)),len(K)-delta]
        if r['code']==4 and not even:
            rawcells=[((Q(nextafter(float(u),-inf))+u)/2,(Q(nextafter(float(u),inf))+u)/2)for u in k]
            lo,hi=max(((rawcells[j][0]-rawcells[i][1])/(j-i),i,j) for i in range(len(k))for j in range(i+1,len(k))),min(
                ((rawcells[j][1]-rawcells[i][0])/(j-i),i,j)for i in range(len(k))for j in range(i+1,len(k)))
            if lo[0]>hi[0]:verdict='excluded'
            else:
                delta=(lo[0]+hi[0])/2
                assert delta>0
                amin=max(a-i*delta for i,(a,b) in enumerate(rawcells))
                amax=min(b-i*delta for i,(a,b) in enumerate(rawcells))
                assert amin<=amax
                anchor=(amin+amax)/2
                assert all(a<=anchor+i*delta<=b for i,(a,b) in enumerate(rawcells))
                verdict='strict witness' if all(a<anchor+i*delta<b for i,(a,b) in enumerate(rawcells))else 'closed witness only'
            rounded.append([*frame,r['surface'],r['axis'],r['offset'],len(k),verdict,list(lo[1:]),list(hi[1:])])
        counts['shifted byte checks']+=len(x['shift'])
        counts['shifted same-value collisions']+=sum(y for _,y in x['shift'])
        result.append([*frame,r['surface'],r['nurbs'],r['axis'],r['offset'],r['code'],d,len(M)-2,even,inside_equal,
            uniform,quasi,piB,clamped,r['periodic'],r['closed'],status,wr])
assert not expected and len(result)==(6 if mode=='net' else 1686)
print(json.dumps({'counts':counts,'codeClassifications':C,'rows':result,**({'code4RoundingCellChecks':rounded}if rounded else {})},sort_keys=True,separators=(',',':')))
