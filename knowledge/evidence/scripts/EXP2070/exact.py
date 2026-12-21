from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
active={x['h']:x.get('sel',{}).get('selected') for x in json.load(open(sys.argv[2]))['rows']}
earlier=json.load(open(S/'EXP2061/proof.json'))
early={(x['h'],x['sourceHash'],x['rawFace']) for x in earlier}

def arm(s):
    b=bytes.fromhex(s[2])
    assert len(b)==s[1]-s[0] and not len(b)%8
    v=tuple(x for (x,) in struct.iter_unpack('>d',b))
    return v

def axis(r):
    n,d,z=r['n'],r['degree'],r['nKnots']
    k,m=arm(r['knots']), r['mult']
    assert len(k)==len(m)>=z and all(x in (0,-3.14158e13) for x in k[z:]) and not any(m[z:])
    assert all(x!=-3.14158e13 for x in k[:z]) and tuple(sorted(set(k[:z])))==k[:z]
    assert all(1<=u<=d+1 for u in m[:z])
    W=tuple(v for v,j in zip(k[:z],m[:z]) for _ in range(j))
    G=tuple(Q(v) for v in W)
    assert 0<d<n and len(G)==n+d+1
    cells=[j for j in range(d,n) if G[j]<G[j+1]]
    assert cells and (G[cells[0]],G[cells[-1]+1])==(G[d],G[n])
    intervals=[arm(r['original']),arm(r['extended'])]
    match=[tuple(I)==(G[d],G[n]) for I in intervals]
    exactbits=[struct.pack('>2d',W[d],W[n]).hex()==r[k0][2] for k0 in ('original','extended')]
    return G,d,n,cells,match,exactbits

def cast(G,p,i,x,V):
    a=list(V)
    assert len(a)==p+1 and G[i]<=x<=G[i+1]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            l=i-p+j
            h=G[l+p+1-r]-G[l]
            assert h>0
            f=(x-G[l])/h
            a[j]=tuple((1-f)*v+f*w for v,w in zip(a[j-1],a[j]))
    return a[p]

def slope(G,p,i,x,V):
    diff=[]
    for j,(a,b) in enumerate(zip(V,V[1:])):
        l=i-p+j
        h=G[l+p+1]-G[l+1]
        assert h>0
        diff.append(tuple(p*(v-u)/h for u,v in zip(a,b)))
    return cast(G[1:-1],p-1,i-1,x,diff)

def seam(r):
    A=[axis(a) for a in r['axes']]
    dim=r['dim']; flat=arm(r['controls'])
    N=[a[2] for a in A]
    assert len(flat)==N[0]*N[1]*dim and dim==(4 if r['rat'] else 3)
    assert all(v!=-3.14158e13 for v in flat)
    items=[tuple(map(Q,flat[i:i+dim])) for i in range(0,len(flat),dim)]
    if dim==3:items=[(*x,Q(1)) for x in items]
    assert all(v[3]>0 for v in items)
    result=[]
    for a,(G,d,n,ts,domains,bits) in enumerate(A):
        r0=r['axes'][a]
        if not r0['periodic']: continue
        j=1-a
        H,h,m,ss,_,_=A[j]
        rec=dict(axis=a,degree=d,transverse=h,axisCells=[ts[0],ts[-1]],domainsAgree=domains,domainBitsAgree=bits,closed=r0['closed'])
        if not r0['closed'] or not all(domains) or not all(bits):
            result.append({**rec,'refused':'independent literal closed/domain gate'})
            continue
        def side(ix,x,it,t):
            J=range(it-h,it+1)
            def p(u,v):
                i,j=(u,v) if a==0 else (v,u)
                return items[i*N[1]+j]
            V=[cast(H,h,it,t,[p(u,v) for v in J]) for u in range(ix-d,ix+1)]
            P=cast(G,d,ix,x,V)
            W=slope(G,d,ix,x,V)
            assert P[-1]>0
            return (tuple(y/P[-1] for y in P[:3]),
                    tuple((w*P[-1]-W[-1]*y)/(P[-1]**2) for y,w in zip(P[:3],W[:3])))
        tally=[0,0,0]
        first_pos=first_der=None
        count=4*h+1
        wrong_limit=[0,0,0]
        wrong_derivative=0
        for it in ss:
            t0=(H[it]+H[it+1])/2
            p0,d0=side(ts[0],G[d],it,t0)
            p1,d1=side(ts[-1],G[n],it,t0)
            wrong_limit[0]+=1
            wrong_limit[1]+=side(ts[0],(G[ts[0]]+G[ts[0]+1])/2,it,t0)[0]==p1
            wrong_limit[2]+=side(ts[-1],(G[ts[-1]]+G[ts[-1]+1])/2,it,t0)[0]==p0
            wrong_derivative+=d0==tuple(-x for x in d1)
            for k in range(count):
                t=H[it]+(H[it+1]-H[it])*Q(k,count-1)
                p,dp=side(ts[0],G[d],it,t)
                q,dq=side(ts[-1],G[n],it,t)
                if p!=q and first_pos is None:first_pos=[it,k,count-1]
                if dp!=dq and first_der is None:first_der=[it,k,count-1]
                tally[0]+=1
                tally[1]+=p==q
                tally[2]+=dp==dq
        result.append({**rec,'checked':tally,'wrongInteriorLimits':wrong_limit,'reverseDerivativeMatches':wrong_derivative,'firstPositionMismatch':first_pos,'firstDerivativeMismatch':first_der})
    return {k:r[k] for k in ('h','cfg','code','sourceHash','stream','frame','rawFace','rawBody','surface','nurbs')}|dict(
        cfgMatchesPriorSelection=active[r['h']]==r['cfg'],repeatedE2061FrameFace=(r['h'],r['sourceHash'],r['rawFace']) in early,
        axes=result,xyzWeightDigest=hashlib.sha256(bytes.fromhex(r['controls'][2])).hexdigest())

out=[]
frames=json.load(sys.stdin)
for f in frames:
    for r in f.get('rows',[]):
        try: out.append(seam(r))
        except (AssertionError,ValueError,ZeroDivisionError):
            out.append({k:r[k] for k in ('h','sourceHash','cfg','stream','frame','rawFace')}|{'refused':'independent exact spline array gate'})
print(json.dumps(dict(frameCount=len(frames),nativePeriodic=sum(f.get('nativePeriodic',0) for f in frames),wireRefused=sum(len(f.get('refused',[])) for f in frames),rows=out),sort_keys=True,separators=(',',':')))
