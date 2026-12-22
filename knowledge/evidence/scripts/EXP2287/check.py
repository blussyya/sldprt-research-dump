from pathlib import Path
import sys
S=Path(sys.argv[1])
p=S/'EXP2079/exact.py'
q=p.read_text()
exec(compile(q[:q.index('ref={}')]+q[q.index('ctx={}'):q.index('out=[]')],str(p),'exec'))
P=json.loads((S/'EXP2109/scope.json').read_text())
R=json.loads((S/'EXP2109/proof.json').read_text())
src,=[s for s in P if s['h'].startswith('5f8e9db3')]
ref={v['curve']:v for v in src['rows']}
C={x['curve']:x for x in R['curves'] if x['curve'] in ref and x['scope']==[src[k] for k in ('h','code','config','stream','frame','expandedDigest','streamDigest')]}
ctrl={k:{i for i,v in enumerate(c['rows']) if v[-1] is not None} for k,c in C.items()}
assert ctrl=={76:{1,13},92:{10,22}}
assert all(c['counts']['strict cylinder-only box witness']==len(ctrl[k]) and
           c['counts']['cylinder interval exclusion']==len(c['rows'])-len(ctrl[k]) for k,c in C.items())
counts=Counter()
out=[]
for f in json.load(sys.stdin):
 assert tuple(f[k] for k in ('h','stream','frame','streamDigest','expandedDigest'))==tuple(src[k] for k in ('h','stream','frame','streamDigest','expandedDigest'))
 seen={k:surface(r) for r in f['rows'] for k in [r['surface']]}
 for r in f['rows']:
    c=ref.pop(r['curve']);B=seen[r['surface']]
    own=C[r['curve']]
    assert r['support']==own['support'] and r['face']==own['splineFace']
    assert r['support'][0][1]=='B_SURFACE' and r['support'][1][1]=='CYLINDER'
    assert [r['chart'],r['id'],r['count'],r['data'][0]]==[c['chart'],c['companion'],c['chartRows'],c['fieldStart']]
    data=bytes.fromhex(r['data'][2]); xyz=bytes.fromhex(r['xyz'][2])
    assert len(data)==32*r['count'] and len(xyz)==24*r['count']
    assert [[r['data'][0]+32*j,r['data'][0]+32*j+16] for j in range(r['count'])]==c['residual']
    cases=[]
    for j,(q,w) in enumerate(zip(struct.iter_unpack('>4d',data),struct.iter_unpack('>3d',xyz),strict=True)):
        bits=data[32*j:32*j+16]; points=xyz[24*j:24*j+24]
        count=j in ctrl[r['curve']]
        if not all(isfinite(z) and z!=-3.14158e13 for z in (*q[:2],*w)):
            cases.append([j,count,'nonfinite',False,[],[]]);counts['nonfinite']+=1;continue
        uv=tuple(map(dec,q[:2])); pt=tuple(map(dec,w))
        U=tuple(cell(x,bool(bits[i*8]&128)) for i,x in enumerate(q[:2]))
        X=tuple(cell(x,bool(points[i*8]&128)) for i,x in enumerate(w))
        central=eval3(B,uv,True)
        label=result(central,pt,X)
        ex=central is not None and excluded(B,uv,U,X,central)
        nocylinder=not count
        counts[label]+=1
        counts['wholeUVBoxSplineExcluded']+=ex
        counts['wholeUVOrIndependentCylinderExcluded']+=ex or nocylinder
        counts['fourCylinderWitness:wholeSplineExcluded']+=count and ex
        counts['fourCylinderWitness:undecided']+=count and not ex
        neg=[('swapped',result(eval3(B,uv[::-1]),pt,X))]
        if all(isfinite(z) and z!=-3.14158e13 for z in q[2:]):
            neg.append(('otherWords',result(eval3(B,tuple(map(dec,q[2:]))),pt,X)))
        neg.extend((k,result(eval3(T,uv),pt,X)) for k,T in sorted(seen.items()) if k!=r['surface'])
        ends=[i for i,k,p in r['limits'] if k=='L' and bytes.fromhex(p[2])==points]
        cases.append([j,count,label,ex,neg,ends])
    assert len(r['limits'])==len(own['limits'])==len(own['terminal'])==2
    for (limit,kind,_),(li,kn,cells),(idx,*_) in zip(r['limits'],own['limits'],own['terminal'],strict=True):
        assert (limit,kind,cells)==(li,kn,[0])
        assert [i for i,study in enumerate(cases) if limit in study[-1]]==[idx]
    out.append([r['curve'],r['surface'],r['nurbs'],r['face'],r['rat'],[(x[1],x[2]) for x in B[0]],cases])
assert not ref
print(json.dumps(dict(counts=counts,curves=sorted(out),scope=src['h']),sort_keys=True,separators=(',',':')))
