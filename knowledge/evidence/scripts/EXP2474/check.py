from pathlib import Path
from hashlib import sha256
from fractions import Fraction as Q
import json
import sys
s,domain,src=map(Path,sys.argv[1:])
a=json.loads(domain.read_text())
prev=src.read_bytes()
assert sha256(prev).hexdigest()=='3c4efa65dff708e2948e6d8ce652af6fcd5676fb7e3186c44af0202ac38bc848'
b=prior=json.loads(prev)
want={(r['h'],r['edge'],r['fin']):r for r in b['rows'] if r['group']=='net' and r['state']=='compared'}
assert len(want)==5
t={(r['h'],e['edge'],v['fin']):(r,e,v) for r in a for e in r['edges'] for v in e['terms'] if v['hostType']=='B_SURFACE'}
base=s/'EXP2465/check.py'
ns={'__name__':'exact_surface_dependency'}
code=base.read_text()
assert code.count('prior=json.load(open(sys.argv[1]))')==1
sys.argv=[str(base),str(domain),str(s)]
exec(compile(code.split('prior=json.load(open(sys.argv[1]))')[0],str(base),'exec'),ns)
word,surface,at=(ns[k] for k in ('word','surface','at'))
out=[]
for r in json.load(sys.stdin):
    for e in r['edges']:
        for v in e['terms']:
            key=(r['h'],e['edge'],v['fin'])
            if key not in want:continue
            p=want.pop(key)
            d,g,h=t[key]
            assert all(r[k]==d[k] for k in ('code','group','cfg','expandedDigest','stream'))
            assert g['literalPrimary']==e['literalPrimary'] and g['body']==e['body']
            assert h=={k:x for k,x in v.items() if k not in ('checkInput','surfaceInput')}
            assert h['periodic']==0 and not h['rational'] and v['actualHostIdentity'] and p['host']==v['host']
            u=v['checkInput']; K=[word(k) for k,m in zip(u['knots'],u['multiplicity']) for _ in range(m)]
            W=list(map(word,u['controls']));C=list(zip(W[::2],W[1::2]));d=v['degree'];n=len(C)
            assert len(K)==n+d+1
            ends=[]
            for w in v['parameters']:
                x=word(w['word'])
                ind=[j for j in range(d,n) if K[j]<K[j+1] and K[j]<=x<=K[j+1]]
                assert ind and len(ind)<=2
                yy=[at(C,K,d,j,x) for j in ind]
                assert all(y[0]==yy[0][0] for y in yy)
                ends.append(yy[-1])
            assert v['surfaceInput']['vertices']==[0,0]
            X=surface(v['surfaceInput'],ends)
            assert len(p['axes'])==len(X['axisBounds'])==2
            for s1,s2 in zip(p['axes'],X['axisBounds']):
                for k,j in [('canonical','canonicalPosition'),('original','originalPosition'),('extended','extendedPosition')]:
                    assert [w[0] for w in s1['positions'][k]]==s2[j]
            out.append(dict(h=r['h'],code=r['code'],cfg=r['cfg'],edge=e['edge'],fin=v['fin'],host=v['host'],exactUVHash=sha256(repr(ends).encode()).hexdigest(),surface=X))
assert not want
assert len(out)==5
print(json.dumps(sorted(out,key=lambda v:(v['h'],v['edge'])),sort_keys=True,separators=(',',':')))
