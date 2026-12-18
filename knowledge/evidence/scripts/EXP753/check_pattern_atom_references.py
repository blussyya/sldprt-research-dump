from collections import Counter
import gzip
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml

proof = {q[0]:q for q in json.loads(Path(sys.argv[3]).read_text())['rows']}
prior = {(d,i): r for d,i,r in json.load(gzip.open(P/'EXP179'/'ranges.json.gz')) if d=='c613782b'}
fields=[]
out=[]
count=Counter()
feature_bytes={}
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d!='c613782b':
        continue
    ss={s['type']:s for s in f['streams']}
    kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
    names={(int(n.get('id')),n.get('Name')) for n in xml(kw) if n.get('id') and n.get('Name')}
    S={s['name']:s for s in f['streams']}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        cfgname=s['name'].removesuffix('-ResolvedFeatures')
        if cfgname not in proof:
            continue
        q=proof.pop(cfgname)
        cfg=int(re.search(r'Config-(\d+)-ResolvedFeatures',s['name'])[1])
        b=s['data']
        atoms=q[-1][8]
        i=S[cfgname]['id']
        prior_atoms=[(p,k) for p,z,t,*rest in prior[d,i] if t=='atom' for k in rest]
        assert [(ofs,k) for ind,ofs,k,_,name in atoms]==prior_atoms
        index={ind:[ofs,k,kind] for ind,ofs,k,kind,label in atoms}
        assert q[2]==unpack_from('<I',b,0)[0]
        assert q[-4][0]==3 and q[5]=='checked through counted atoms and ghosts'
        assert not q[-3][-1]
        nodes=sorted((p,k) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in names)
        j,=[j for j,(_,k) in enumerate(nodes) if k==107]
        start=nodes[j][0]
        stop=nodes[j+1][0]
        refs=[]
        for rel in (183,191):
            at=start+rel
            v=unpack_from('<H',b,at)[0]
            assert v in index and v<q[2]
            ofs,k,kind=index[v]
            assert kind==6
            assert v in (85,86)
            fields.append([d,s['id'],at,at+2,'linearPattern.configurationAtomReference'])
            refs.append([rel,v,ofs,k,kind])
        assert [r[3] for r in refs]==[108,107]
        short,other=unpack_from('<HI',b,start+524)
        feature_bytes[cfg]=b[start:stop]
        count['atomReferences']+=2
        count['independentlyIndexedAtoms']+=len(atoms)
        out.append([d,s['id'],cfg,i,start,stop,q[2],refs,short,other])
assert not proof
assert len(feature_bytes[2])==len(feature_bytes[3])==11438
diff=[j for j,(u,v) in enumerate(zip(feature_bytes[2],feature_bytes[3])) if u!=v]
assert diff==[183,191,526]
print(json.dumps(dict(counts=count,configTwoThreeDifferences=diff,rows=sorted(out),fields=sorted(fields)),indent=2,sort_keys=True))
