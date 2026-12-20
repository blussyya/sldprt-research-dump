"""Test exact homogeneous support equations on each literal trim cell."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import comb, isfinite
from pathlib import Path
import json
import lzma
import struct
import sys


def load_words(s):
    if s is None:
        return None
    out=[]
    for word in s['words']:
        v=struct.unpack('>d',bytes.fromhex(word))[0]
        if not isfinite(v) or v == -3.14158e13:
            return None
        out.append(F(v))
    return out


def digest(obj):
    return sha256(json.dumps(obj,separators=(',',':')).encode()).hexdigest()


def add(a,b):
    n=max(len(a),len(b))
    return tuple((a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(n))


def scale(a,x):
    return tuple(x*t for t in a)


def minus(a,b):
    return add(a,scale(b,-1))


def mul(a,b):
    out=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            out[i+j]+=x*y
    return tuple(out)


def sq(a):
    return mul(a,a)


def lin(P,v):
    out=(F(0),)
    for p,x in zip(P,v):
        out=add(out,scale(p,x))
    return out


def length2(v):
    return sum(x*x for x in v)


def norm_poly(P):
    out=(F(0),)
    for p in P:
        out=add(out,sq(p))
    return out


def eval_poly(a,t):
    v=F(0)
    for x in reversed(a):
        v=v*t+x
    return v


def to_power(c):
    d=len(c)-1
    return tuple(sum(c[i]*comb(d,i)*comb(d-i,k-i)*(-1)**(k-i) for i in range(k+1))
                 for k in range(d+1))


def sign(v):
    return (v>0)-(v<0)


def exact_dist_bin2(v):
    if not v:
        return None
    k=(v.numerator.bit_length()-v.denominator.bit_length())//2
    while F(2)**(2*k)>v:
        k-=1
    while F(2)**(2*k+2)<=v:
        k+=1
    return [k,k+1]


def delta2(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def candidate(s):
    if 'raw' not in s:
        return None,s['reason']
    v={k:load_words(x) for k,x in s['raw'].items()}
    if any(x is None for x in v.values()):
        return None,'null or nonfinite support field'
    kind=s['type']
    O=v.get('pvec',v.get('centre'))
    A=v.get('axis',v.get('normal'))
    r=v.get('radius',[None])[0]
    if A is not None and not length2(A):
        return None,'zero support axis or normal'
    if kind in ('CYLINDER','SPHERE','CONE') and r<=0:
        return None,'nonpositive support radius'
    if kind=='CONE':
        if length2(A)!=1:
            return None,'cone axis not exactly unit'
        si=v['sin_half_angle'][0]
        co=v['cos_half_angle'][0]
        if si==0 or co<=0:
            return None,'unsupported cone angle signs'
    if kind=='TORUS':
        if not v['major_radius'][0]>v['minor_radius'][0]>0:
            return None,'non-ring torus'
    return (kind,O,A,r,v),None


def equation(model,B):
    kind,O,A,r,v=model
    X=[to_power(tuple(p[j] for p in B)) for j in range(4)]
    W=X.pop()
    Q=[minus(p,scale(W,o)) for p,o in zip(X,O)]
    if kind=='PLANE':
        return lin(Q,A),True,W
    d2=norm_poly(Q)
    if kind=='SPHERE':
        return minus(d2,scale(sq(W),r*r)),True,W
    aa=length2(A)
    qa=lin(Q,A)
    rr=minus(d2,scale(sq(qa),1/aa))
    if kind=='CYLINDER':
        return minus(rr,scale(sq(W),r*r)),True,W
    if kind=='CONE':
        si=v['sin_half_angle'][0]
        co=v['cos_half_angle'][0]
        axial=add(scale(W,r*co),scale(qa,si))
        # The squared cone is necessary on either nappe. Require a nonnegative
        # raw reference radius over the full cell before accepting the branch.
        branch=all(r*co*p[3]+si*sum((x-y*p[3])*a for x,y,a in zip(p[:3],O,A))>=0 for p in B)
        return minus(scale(rr,co*co),sq(axial)),branch,W
    R=v['major_radius'][0];r=v['minor_radius'][0]
    side=add(d2,scale(sq(W),R*R-r*r))
    return minus(sq(side),scale(mul(rr,sq(W)),4*R*R)),True,W


def classify(s,cells,occupied,knots,controls,degree,ends,trim):
    public={k:v for k,v in s.items() if k!='raw'}
    if 'raw' in s:
        public['rawFieldOffsets']={k:[x['start'],x['end']] if x else None for k,x in s['raw'].items()}
    model,why=candidate(s)
    if why:
        return {**public,'status':why}
    poly=[];fresh=None;all_branch=True
    for idx,B in enumerate(cells):
        q,branch,W=equation(model,B)
        poly.append(q);all_branch&=branch
        if any(q) and fresh is None:
            # A degree-D polynomial cannot vanish at D+1 distinct interior rationals.
            m=len(q)+1
            for j in range(1,m):
                t=F(j,m)
                z=eval_poly(q,t)
                if z:
                    fresh={'spanOrdinal':idx,'t':[j,m],'sign':sign(z)}
                    ii,lo,hi=occupied[idx]
                    U=lo+t*(hi-lo)
                    H=de_boor(U,ii,degree,knots,controls)
                    power=[to_power(tuple(p[j] for p in B)) for j in range(4)]
                    assert all(x==eval_poly(a,t) for x,a in zip(H,power))
                    direct,_,_=equation(model,[H])
                    assert direct==(z,)
                    if model[0]=='PLANE':
                        fresh['gapPow2Metres']=exact_dist_bin2(z*z/(eval_poly(W,t)**2*length2(model[2])))
                    break
            assert fresh
    def endpoints(P):
        return [(not any(equation(model,[[*p,F(1)]])[0]) and equation(model,[[*p,F(1)]])[1]) if p is not None else None for p in P]
    proof=[[[x.numerator,x.denominator] for x in q] for q in poly]
    return {**public,'status':'whole exact analytic support' if fresh is None and all_branch else
            ('nonzero exact interior witness' if fresh else 'cone branch not certified'),
            'literalComputedEndpointsOnSupport':endpoints(ends),
            'savedWrapperEndpointsOnSupport':endpoints(trim),
            'spanCount':len(poly),'zeroSpanCount':sum(not any(q) for q in poly),
            'coefficientDigest':digest(proof),'witness':fresh,'literalBranchCertified':all_branch}


def span_key(f):
    return (f['h'],f['stream'],f['frame'])


S,previous,prior_joins=map(Path,sys.argv[1:])
old=json.loads(lzma.decompress(previous.read_bytes()))
older={span_key(f):f for f in old['frames']}
joins={(r['h'],r['stream'],r['frame'],r['archivedRawEdge']):r for r in json.loads(prior_joins.read_text())['rows']}
assert len(joins)==60
source=S/'EXP1552/check.py'; e={}
exec(compile(source.read_text().split('P=json.load(sys.stdin)')[0],str(source),'exec'),e)
bezier,de_boor,project=(e[k] for k in ['bezier','de_boor','project'])
counts=Counter(); types=Counter(); result=[]
for f in json.load(sys.stdin):
    prior=older.pop(span_key(f))
    for k in ('h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest'):
        assert f[k]==prior[k]
    byedge={r['edge']:r for r in prior['rows']}
    rr=[]
    for r in f['data']:
        old=byedge.pop(r['edge'])
        for k in ['edge','body','trim','curve','finOrder','faceIds','shape','trimSense','curveSense']:
            assert old[k]==r[k]
        assert r['status']=='bound' and old['wholeAdmittedIntervalRepresented']
        b=r['shape'];d,n,j=b['degree'],b['controlCount'],b['dim']
        assert not b['periodic'] and b['rational'] and d in (2,3) and j==4
        q={k:load_words(v) for k,v in r['slots'].items()}
        k=[x for x,m in zip(q['knots'],r['mult']) for _ in range(m)]
        h=q['controls']; pts=[h[i:i+4] for i in range(0,len(h),4)]
        t=q['param1'][0];u=q['param2'][0]
        a,z=sorted([t,u])
        assert k[d]<=a<z<=k[n] and len(k)==n+d+1 and len(pts)==n
        B=[];occupied=[]
        for i in range(d,n):
            lo,hi=max(a,k[i]),min(z,k[i+1])
            if lo<hi:
                cell=bezier(lo,hi,i,d,k,pts)
                assert all(p[3]>0 for p in cell)
                assert project(cell[0])==project(de_boor(lo,i,d,k,pts))
                assert project(cell[-1])==project(de_boor(hi,i,d,k,pts))
                B.append(cell);occupied.append((i,lo,hi))
        assert len(B)==old['spanCount'] and all(project(a[-1])==project(z[0]) for a,z in zip(B,B[1:]))
        assert digest([[[[v.numerator,v.denominator] for v in p] for p in b0] for b0 in B])==old['exactBernsteinControlDigest']
        endpoints=[project(B[0][0]),project(B[-1][-1])]
        if t>u:
            endpoints.reverse()
        trim=[q['trim1'],q['trim2']]
        fin=[load_words(x['xyz']) for x in r['endpoints']]
        assert [x==y for x,y in zip(endpoints,trim)]==old['exactTrimPointOrderMatch']
        assert [x==y for x,y in zip(endpoints,fin)]==old['exactFINVertexOrderMatch']
        reversed_fin=[x==y for x,y in zip(endpoints,fin[::-1])]
        assert reversed_fin==old['reversedFINVertexMatch']
        statuses=[classify(s,B,occupied,k,pts,d,endpoints,trim) for s in r['supportEvidence']]
        usable=sum(s['status'] in ('whole exact analytic support','nonzero exact interior witness','cone branch not certified') for s in statuses)
        whole=sum(s['status']=='whole exact analytic support' for s in statuses)
        counts['wrappers']+=1;counts['representedSpans']+=len(B);counts['checkedAnalyticSides']+=usable
        counts['bothSidesChecked']+=usable==2;counts['exactWholeSides']+=whole;counts['bothWhole']+=whole==2
        counts['boundEarlierEndpoints']+=old['status']=='exact finite rational B-curve cut'
        strict=old['status']=='exact finite rational B-curve cut'
        bad=any(s['status']=='nonzero exact interior witness' for s in statuses)
        counts['bothWholeWithEarlierEndpoints']+=whole==2 and strict
        counts['anyInteriorWitness']+=bad
        counts['interiorWitnessDespiteEarlierEndpoints']+=bad and strict
        counts['explicitArchivedMember1']+=r['rawMember']==1
        counts['noMemberWordInReadScope']+=r['rawMember'] is None
        active_match=None
        if strict:
            jn=joins.pop((*span_key(f),r['edge']))
            assert jn['exactBernsteinControlDigest']==old['exactBernsteinControlDigest']
            assert jn['localConfig']==f['config']
            if whole:
                active_match={'alreadyCheckedSelectedEdge':jn['activeEXP1552EdgeId'],'priorConfig':jn['priorConfig']}
                counts['wholeSupportsWithAlreadySelectedMatch']+=whole
        for s in statuses:
            types[s.get('type','no FACE')+' / '+s['status']]+=1
        rr.append({'edge':r['edge'],'body':r['body'],'trim':r['trim'],'curve':r['curve'],
                   'scope':'ordinary archived FeatureBodies LocalBodies; selected status not claimed',
                   'bodyMember':r['rawMember'],'orderedFins':r['finOrder'],
                   'literalIntervalFieldOffsets':old['fieldOffsets'],
                   'exactBernsteinControlDigest':old['exactBernsteinControlDigest'],
                   'earlierEndpointClass':old['status'],'reversedFINControl':reversed_fin,
                   'sides':statuses,'priorPositiveSelectedMatch':active_match})
    assert not byedge
    result.append({k:f[k] for k in ('h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest')}|{'rows':rr})
assert not joins and not older and counts['wrappers']==207 and counts['representedSpans']==879 and counts['boundEarlierEndpoints']==60
print(json.dumps({'counts':counts,'types':types,'frames':result},sort_keys=True,separators=(',',':')))
