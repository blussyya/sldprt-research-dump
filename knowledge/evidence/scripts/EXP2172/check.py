from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
old={(z['h'],z['config'],z['edge'],z['ellipse']):z for z in json.load(lzma.open(S/'EXP1551/proof.json.xz'))}
mit=json.load(open(S/'EXP2148/proof.json'))['cases']
mitold={z['source'] for z in mit}
assert len(mit)==2
C=Counter();J=Counter();FAM=Counter();out=[]; signatures=set()
def arc(a,b,s):
    c=a[0]*b[1]-a[1]*b[0];d=dot(a,b)
    if not c:
        assert d in (-1,1);return 'halfTurn' if d==-1 else 'coincident'
    return 'short' if c*s>0 else 'long'
def sense(k):assert k in ('+','-');return 1 if k=='+' else -1
data=json.load(sys.stdin)
assert len(data)==684
for z in data:
    C[z['status']]+=1
    if z['status']!='boundedNativeRoster':continue
    result=[]
    for e in z['rims']:
        C['directELLIPSE']+=1
        k=(z['h'],z['config'],e['edgeSaved'],e['ellipseSaved'])
        q=old.get(k)
        row=dict(edge=e['edge'],ellipse=e['ellipse'],status=e['status'],
                 e1551Status=q['status'] if q and q['wrapper'] is None else None,e2148Source=z['h'] in mitold,edgeSaved=e['edgeSaved'],ellipseSaved=e['ellipseSaved'])
        result.append(row)
        if q and q['wrapper'] is None:J['EXP1551 direct identity']+=1
        if row['e2148Source']:J['EXP2148 source']+=1
        if e['status']!='joined':J[e['status']]+=1;continue
        C['reciprocalNativeFiniteFIN']+=1
        o=e['source']; M,N,X=(v(o,k) for k in ('centre','normal','x_axis'))
        a,=v(o,'major_radius');b,=v(o,'minor_radius')
        if not ortho(N,X):row['status']='ellipseFrameWithheld';C[row['status']]+=1;continue
        if not a>b>0:row['status']='notStrictEllipse';C[row['status']]+=1;continue
        Y=cross(N,X);U,V=mul(X,a),mul(Y,b)
        samples=[add(M,mul(add(mul(U,1-t*t),mul(V,2*t)),F(1,1+t*t))) for t in range(-4,5)]
        assert len({tuple(s) for s in samples})==9
        resultUV=[]; supports=[]; points=[]
        for f in e['uses']:
            P=[F(struct.unpack('>d',bytes.fromhex(w))[0]) for w in f['point']]; W=sub(P,M)
            uv=(dot(W,X)/a,dot(W,Y)/b)
            resultUV.append(uv);points.append([not dot(W,N),sq(uv)==1])
            assert (add(M,add(mul(U,uv[0]),mul(V,uv[1])))==P)==points[-1][0]
            p,diag=support_on_ring(f['surface'],M,U,V,samples)
            supports.append(dict(fin=f['fin'],face=f['face'],surface=f['surface']['id'],kind=f['surface']['type'],status=p,signedSampleCounts=diag))
        row.update(uses=supports,pointChecks=points)
        valid_points=all(all(x) for x in points);valid_supports=all(f['status']=='exactCompleteRing' for f in supports)
        C['bothExactEllipsePoints' if valid_points else 'storedPointMissesEllipse']+=1
        C['bothExactSupportLoci' if valid_supports else 'supportUncertified']+=1
        if any(x['status']=='strictWholeLocusMismatch' for x in supports):C['strictWholeLocusMismatch']+=1
        if not valid_points or not valid_supports:row['status']='finiteNotCertified';continue
        f0,f1=e['uses'];A,B=resultUV
        s0=sense(f0['finSense'])*sense(e['curveSense']);s1=sense(f1['finSense'])*sense(e['curveSense'])
        assert s0==-s1
        tag=arc(B,A,s0);assert tag==arc(A,B,s1)
        if tag=='coincident':
            row['status']='coincidentActualPoints';C['coincidentActualPoints']+=1;continue
        row.update(status='exactSimpleArc',arc=tag,directionInSavedFrame=s0)
        C['exactSimpleArc']+=1
        C['exactSimpleArc_'+z['group']]+=1
        FAM['+'.join(sorted(x['kind'] for x in supports))+' '+ tag]+=1
        sig=sha256(json.dumps([o['vals'],sorted((u['point'] for u in e['uses'])),tag],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        row['literalBoundarySignature']=sig;signatures.add(sig)
    if result:
        out.append(dict(h=z['h'],group=z['group'],code=z['code'],config=z['config'],body=z['body'],frame=z['expanded'],stream=z['stream'],rows=result))
print(json.dumps(dict(counts=C,controls=J,families=FAM,distinctLiteralGeometrySignatures=len(signatures),sources=out),sort_keys=True,separators=(',',':')))
