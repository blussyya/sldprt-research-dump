"""Apply only the typed old bend's direction and outer-radius vector slots."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys

p=Path(sys.argv[1]);here=Path(__file__).resolve().parent
scope={}
for h,c,i,a,z in json.loads((here/'scope.json').read_bytes())['rows']:
    assert c==7000
    scope.setdefault((h[:8],i),[]).append((a,z))
assert len(scope)==2 and sum(len(x) for x in scope.values())==65
assert sum(z-a for r in scope.values() for a,z in r)==35675
prior={}
for n,expected in {
 1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
 1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
 1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4',
 1941:'bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d'}.items():
    f=p/f'EXP{n}'/('delta.json.xz' if n==1908 else 'delta.json')
    b=f.read_bytes()
    if n==1908:b=lzma.decompress(b)
    assert sha256(b).hexdigest()==expected
    for h,i,j,r in json.loads(b):
        assert j is None
        prior.setdefault((h,i),[]).extend((a,z) for a,z,*_ in r)
raw=(here/'delta.json').read_bytes()
assert sha256(raw).hexdigest()=='79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e'
counts=Counter()
pattern=[(48076,48124),(48124,48156),(55393,55441),(55441,55473)]
delta=json.loads(raw)
assert len(delta)==2 and {i for _,i,_,_ in delta}=={24,38}
for h,i,j,r in delta:
    assert j is None and [(a,z) for a,z,*_ in r]==pattern
    for a,z,label,n,was in r:
        assert len([(g,k) for g,k in scope[h,i] if g<=a<z<=k])==1
        assert all(k<=a or g>=z for g,k in prior.get((h,i),[]))
        assert n==1946 and was=='outside'
        counts[label]+=z-a
assert counts=={'legacyBend.checkedAngleDirectionPairLE64':192,'legacyBend.outerRadiusVectorPairMetresLE64':128}
q=p/'EXP1941/counts.json'
base=json.loads(q.read_bytes())
assert base['remainingBytes']=={'expanded':683,'extracted':6691477} and base['remainingResolvedFeatures']==3724170
base['remainingBytes']['extracted']-=320
base['remainingResolvedFeatures']-=320
base['addedTypedBendVectorBytes']=counts
base['priorCountsSHA256']=sha256(q.read_bytes()).hexdigest()
base['deltaSHA256']=sha256(raw).hexdigest()
print(json.dumps(base,separators=(',',':'),sort_keys=True))
