"""Count disjoint same-stream class words without remapping their bodies."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys

p,index=map(Path,sys.argv[1:]);here=Path(__file__).resolve().parent
ix=index.read_bytes()
assert sha256(ix).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
span={}
for h,i,c,a,z,*_ in json.loads(ix)['rows']:
    if c==9000:span.setdefault((h[:8],i),[]).append((a,z))
pri={}
for n,want in {
    1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
    1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
    1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4'}.items():
    f=p/f'EXP{n}'/('delta.json.xz' if n==1908 else 'delta.json')
    b=f.read_bytes()
    if n==1908:b=lzma.decompress(b)
    assert sha256(b).hexdigest()==want
    for h,i,j,ls in json.loads(b):
        assert j is None
        pri.setdefault((h,i),[]).extend((a,z) for a,z,*_ in ls)
q=p/'EXP1934/counts.json'
base=json.loads(q.read_bytes())
assert base['remainingBytes']=={'expanded':683,'extracted':6691713}
assert base['remainingResolvedFeatures']==3724406
raw=(here/'delta.json').read_bytes()
assert sha256(raw).hexdigest()=='bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d'
rows=json.loads(raw)
assert len({(h,i) for h,i,_,_ in rows})==len(rows)==32 and len({h for h,_,_,_ in rows})==3
C=Counter()
for h,i,j,ls in rows:
    assert j is None and ls==sorted(ls) and all(x[1]<=y[0] for x,y in zip(ls,ls[1:]))
    for a,z,lab,e,prev in ls:
        assert z==a+2 and e==1941 and prev=='outside'
        assert len([(x,y) for x,y in span[h,i] if x<=a<z<=y])==1
        assert all(y<=a or x>=z for x,y in pri.get((h,i),[]))
        C[lab]+=1
assert C=={'shortFaceName.endFaceLocalClassTag':21,'shortFaceName.fromSketchLocalClassTag':97}
base['remainingBytes']['extracted']-=236
base['remainingResolvedFeatures']-=236
base['newShortFaceClassBytes']=236
base['newShortFaceClassWords']=C
base['priorCountsSHA256']=sha256(q.read_bytes()).hexdigest()
base['deltaSHA256']=sha256(raw).hexdigest()
print(json.dumps(base,separators=(',',':'),sort_keys=True))
