from pathlib import Path
from hashlib import sha256
from fractions import Fraction as Q
import json
import sys

s,domain,samples=map(Path,sys.argv[1:])
source=json.loads(samples.read_text())
want={(r['h'],r['edge'],r['fin']):r for r in source}
assert len(want)==len(source)
a=json.loads(domain.read_text())
t={(r['h'],e['edge'],v['fin']):(r,e,v) for r in a for e in r['edges'] for v in e['terms'] if v['hostType']=='B_SURFACE' and (r['h'],e['edge'],v['fin']) in want}
assert want.keys()==t.keys()
base=s/'EXP2465/check.py'
ns={'__name__':'exact_surface_dependency'}
code=base.read_text()
isolate='prior=json.load(open(sys.argv[1]))'
needle="transposeAgrees=negative==xyz,exactXYZDigest=sha256(repr(xyz).encode()).hexdigest())"
assert code.count(isolate)==code.count(needle)==1
sys.argv=[str(base),str(domain),str(s)]
exec(compile(code.split(isolate)[0].replace(needle,needle[:-1]+',calculatedXYZ=xyz)'),str(base),'exec'),ns)
word,surface,at,band=(ns[k] for k in ('word','surface','at','band'))

def squares(x,y):
    return sum((q-p)**2 for q,p in zip(x,y))

def read(w):
    return tuple(map(word,w['words']))

out=[]
for r in json.load(sys.stdin):
    for e in r['edges']:
        for v in e['terms']:
            key=(r['h'],e['edge'],v['fin'])
            if key not in want:
                continue
            p=want.pop(key)
            d,g,h=t[key]
            assert all(r[k]==d[k]==p[k] for k in ('code','group','cfg','expandedDigest','stream'))
            assert g['literalPrimary']==e['literalPrimary'] and g['body']==e['body']
            assert h=={k:x for k,x in v.items() if k not in ('checkInput','surfaceInput')}
            assert h['periodic']==0 and not h['rational'] and v['actualHostIdentity'] and p['host']==v['host']
            u=v['checkInput']; K=[word(k) for k,m in zip(u['knots'],u['multiplicity']) for _ in range(m)]
            W=list(map(word,u['controls']));C=list(zip(W[::2],W[1::2]));d=v['degree'];n=len(C)
            assert len(K)==n+d+1
            trims=list(map(lambda z:word(z['word']),v['parameters']))
            ends=[]
            for x,z in (trims,trims[::-1]):
                indices=[j for j in range(d,n) if K[j]<K[j+1] and
                         ((K[j]<=x<K[j+1]) if x<z else (K[j]<x<=K[j+1]))]
                assert len(indices)==1
                ends.append(at(C,K,d,indices[0],x))
            X=surface(v['surfaceInput'],ends)
            assert len(p['axes'])==len(X['axisBounds'])==2
            for s1,s2 in zip(p['axes'],X['axisBounds']):
                for k,j in [('canonical','canonicalPosition'),('original','originalPosition'),('extended','extendedPosition')]:
                    assert [w[0] for w in s1['positions'][k]]==s2[j]==['interior','interior']
            R=dict(h=r['h'],code=r['code'],cfg=r['cfg'],edge=e['edge'],fin=v['fin'],host=v['host'],candidateFiles=p['candidateFilesForCode'],surface=X)
            if 'calculatedXYZ' not in X:
                out.append(R);continue
            xyz=X.pop('calculatedXYZ')
            F=v['surfaceInput']['points']
            assert [a['vertex'] if a else 0 for a in F]==X['vertices']
            ss=[read(w) for w in v['surfaceInput']['trim']]
            Cmp=[]
            for i,x in enumerate(xyz):
                rr=[]
                for j,f in enumerate(F):
                    if not f: rr.append(None);continue
                    xyzpoint=read(f['xyz']);delta=squares(x,xyzpoint)
                    T=f['tolerance']
                    tol=read(T)[0] if T and T['words']!=['c2bc928f996e0000'] else None
                    assert tol is None or tol>0
                    rr.append(dict(vertex=f['vertex'],point=f['point'],distanceSquaredBand=band(delta),
                        vertexWordBand=band(tol) if tol else None,belowLocalWord=delta<tol*tol if tol else None,
                        savedTrimEqualsVertex=ss[i]==xyzpoint))
                Cmp.append(rr)
            R['worldToVertex']=Cmp
            out.append(R)
assert not want
print(json.dumps(sorted(out,key=lambda v:(v['code'],v['h'],v['edge'])),sort_keys=True,separators=(',',':')))
