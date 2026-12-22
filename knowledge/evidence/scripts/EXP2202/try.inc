case='5abe1f7d7601c07b448769d7afd2481f9159af2fe25c5f6ff3f239d9d896418f'
obs={k:v for k,v in in_groups.items() if k[0]==case}
assert len(obs)==8
normals={}; references={}
for q in obs.values():
    for pid,r in q.items():
        if pid in normals:assert r['N']==normals[pid]
        if pid in references:assert r['X']==references[pid]
        normals[pid]=r['N'];references[pid]=r['X']
assert len(normals)==8
src=Path(__file__).with_name('shared-source.inc');s=src.read_text()
a='def shared_origins(rows,interior=False):';b='def shared_origins(rows,interior=False,override=(),collect=False):'
assert s.count(a)==1;s=s.replace(a,b)
a="        NN={j:[tuple(map(Q,read(pls[j][0]))),tuple(map(Q,read(pls[j][1]))),tuple(in_cell(v,interior) for v in read(pls[j][0]))] for j in skeys}"
b="""        NN={j:[tuple(map(Q,read(pls[j][0]))),tuple(map(Q,read(pls[j][1]))),tuple(in_cell(v,interior) for v in read(pls[j][0]))] for j in skeys}
        for j,k,value in override:
            prev=read(pls[j][1])[k];lo,hi=in_cell(prev,'interiorSigned')
            assert lo<=value<=hi and struct.pack('>d',float(value))==struct.pack('>d',prev)
            n=list(NN[j][1]);n[k]=value;NN[j][1]=tuple(n)"""
assert s.count(a)==1;s=s.replace(a,b)
a='        out.append(dict(h=h,points=len(pkeys),planes=len(skeys),equalities=len(A),variables=len(bb),**status))'
b='''        if collect:
            status['_uses']=uses
            if x: status['_points']=X;status['_origins']=O1
            else: status['_dual']=lam
        out.append(dict(h=h,points=len(pkeys),planes=len(skeys),equalities=len(A),variables=len(bb),**status))'''
assert s.count(a)==1;s=s.replace(a,b)
exec(compile(s,str(src),'exec'))
X=[]
for j,n in sorted(normals.items()):
    for k,v in enumerate(read(n)):
        a,b=in_cell(v,'interiorSigned');v0=Q(v)
        for direction,endpoint in [('lower',a),('upper',b)]:
            t=(v0+endpoint)/2
            if t==v0 or struct.pack('>d',float(t))!=struct.pack('>d',v):continue
            result,=shared_origins(obs,interior='interiorSigned',override=((j,k,t),))
            ok=result['fixedNormalsSharedOriginsFeasible']
            X.append(dict(plane=j,component=k,direction=direction,feasible=ok,
                          witnessDigest=result.get('witnessDigest')))
live,=shared_origins(obs,interior='closedSigned',collect=True)
cut,=shared_origins(obs,interior='deepSigned',collect=True)
assert live['fixedNormalsSharedOriginsFeasible'] and cut['strictTiesEvenExcludedAtFixedNormals'] and live['_uses']==cut['_uses']
slopes=defaultdict(lambda:[Q(0)]*3)
for q,v in zip(live['_uses'],cut['_dual']):
    j=q['plane'];P=live['_points'][q['point']];O=live['_origins'][j]
    for k,(a,b) in enumerate(zip(P,O)):slopes[j][k]+=v*(a-b)
combo=[]
for f in (Q(1,8),Q(1,2),Q(7,8)):
    variants=[]
    for j,n in sorted(normals.items()):
        for k,v in enumerate(read(n)):
            a,b=in_cell(v,'interiorSigned');v0=Q(v);sgn=slopes[j][k]
            t=v0+f*((b if sgn>0 else a)-v0)
            if sgn and t!=v0 and struct.pack('>d',float(t))==struct.pack('>d',v):variants.append((j,k,t))
    if not variants:continue
    result,=shared_origins(obs,interior='interiorSigned',override=variants)
    combo.append(dict(fraction=str(f),changedComponents=len(variants),feasible=result['fixedNormalsSharedOriginsFeasible'],witnessDigest=result.get('witnessDigest')))
def scaled(v,w):
    p=[v*x for x in w];return min(p),max(p)
normalChange=(Q(0),Q(0));groups=defaultdict(dict);origins={};positive=[]
for q,k in zip(live['_uses'],cut['_dual']):
    j,i=q['plane'],q['point'];R=groups[j]
    if i not in R:R[i]=[Q(0),q['P']]
    assert R[i][1]==q['P']
    R[i][0]+=k
    if j in origins:assert origins[j]==q['O']
    else:origins[j]=q['O']
for j,R in sorted(groups.items()):
    P=[(v,read(W)) for v,W in R.values()]
    C=sum(v for v,W in P)
    for i,(vn,vo) in enumerate(zip(read(normals[j]),read(origins[j]))):
        S=scaled(-C,in_cell(vo,'closedSigned'))
        for v,W in P:S=radd(S,scaled(v,in_cell(W[i],'closedSigned')))
        D=rsub(in_cell(vn,'closedSigned'),(Q(vn),Q(vn)))
        F=rmul(D,S)
        normalChange=radd(normalChange,F)
        if F[1]>0:positive.append([j,i])
def unit_rounds(v,words):
    raw=read(words);d=dot(v,v);assert d>0
    results=[]
    for x,y in zip(v,raw):
        if x==0:results.append(y==0);continue
        l,h=in_cell(y,'closedSigned')
        a,b=(-h,-l) if x<0 else (l,h)
        if a<0 or b<0:results.append(False);continue
        results.append(a*a*d<x*x<b*b*d)
    return all(results)

def frames_with_unit_directions(group_normals,group_references,changed=None,axis=None,t=None):
    rows=[]
    for j,w in sorted(group_normals.items()):
        N=list(map(Q,read(w)));X=tuple(map(Q,read(group_references[j])))
        if j==changed:N[axis]=t
        d=dot(N,N);r=dot(N,X)
        O=tuple(x-r*n/d for x,n in zip(X,N))
        assert any(O) and dot(O,N)==0
        rows.append(dict(plane=j,normalizedNormalRoundtrip=unit_rounds(N,w),
                         orthogonalUnitXRoundtrip=unit_rounds(O,group_references[j])))
    return rows

deep=[]
for j,k in positive:
    v=read(normals[j])[k];a,b=in_cell(v,'deepSigned');q=Q(v)
    for direction,w in [('lower',a),('upper',b)]:
        t=(q+w)/2
        if t==q or struct.pack('>d',float(t))!=struct.pack('>d',v):continue
        result,=shared_origins(obs,interior='deepSigned',override=((j,k,t),))
        ok=result['fixedNormalsSharedOriginsFeasible']
        deep.append(dict(plane=j,component=k,direction=direction,feasible=ok,witnessDigest=result.get('witnessDigest'),
                         unitFrameWitnesses=frames_with_unit_directions(normals,references,j,k,t) if ok else None))
additional=[]
for h0 in sorted({h for h,i in in_groups if h!=case}):
    other={k:q for k,q in in_groups.items() if k[0]==h0};No={};Xo={}
    for rows in other.values():
        for j,r in rows.items():
            if j in No:assert No[j]==r['N'] and Xo[j]==r['X']
            No[j]=r['N'];Xo[j]=r['X']
    check,=shared_origins(other,interior='interiorSigned');assert check['fixedNormalsSharedOriginsFeasible']
    F=frames_with_unit_directions(No,Xo)
    additional.append(dict(h=h0,incidences=check['equalities'],planes=F,witnessDigest=check['witnessDigest'],
                           allUnitFrameWordsRoundtrip=all(r['normalizedNormalRoundtrip'] and r['orthogonalUnitXRoundtrip'] for r in F)))
print(json.dumps(dict(source=case,axesChecked=len(X),positive=sum(q['feasible'] for q in X),results=X,simultaneousGradientChecks=combo,
                      dualNormalCorrectionUpperSign=(normalChange[1]>0)-(normalChange[1]<0),positiveCorrectionSlots=positive,deepAxisChecks=deep,additionalFixedDirectionCases=additional),sort_keys=True,separators=(',',':')))
