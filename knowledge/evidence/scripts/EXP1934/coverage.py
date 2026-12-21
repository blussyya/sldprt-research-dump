"""Count only disjoint class and zero-context slots in the authenticated outside ranges."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1]);here=Path(__file__).resolve().parent
baseline=json.loads((p/'EXP1921/counts.json').read_bytes())
assert baseline['remainingBytes']=={'expanded':683,'extracted':6692405}
assert baseline['remainingResolvedFeatures']==3725098
old={}
for n,raw,expected in (
    (1908,lzma.decompress((p/'EXP1908/delta.json.xz').read_bytes()),'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f'),
    (1921,(p/'EXP1921/delta.json').read_bytes(),'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567')):
    assert sha256(raw).hexdigest()==expected
    for h,i,j,v in json.loads(raw):
        assert j is None
        old.setdefault((h,i),[]).extend((a,z) for a,z,*_ in v)
space={}
for h,c,i,a,z in json.loads((here/'scope.json').read_bytes())['rows']:
    space.setdefault((h[:8],i),[]).append((a,z))
assert sum(len(x) for x in space.values())==870
assert sum(z-a for v in space.values() for a,z in v)==36614
raw=(here/'delta.json').read_bytes()
assert sha256(raw).hexdigest()=='bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4'
count=Counter()
roles=Counter()
rows=json.loads(raw)
assert len(rows)==21 and len({r[0] for r in rows})==12
for h,i,j,ls in rows:
    assert j is None and len(ls)%2==0
    assert ls==sorted(ls) and all(a[1]<=b[0] for a,b in zip(ls,ls[1:]))
    for a,b in zip(ls[::2],ls[1::2]):
        start,mid,typ,e,v=a
        m,end,zero,ep,vp=b
        assert start<mid==m==end-2 and ep==e==1934 and vp==v=='outside'
        assert zero=='literalFaceName.contextNull'
        assert (typ,mid-start) in [('literalFaceName.twoWordEndFaceDeclaration',26),
            ('literalFaceName.threeWordEndFaceDeclaration',30),('literalFaceName.threeWordSketchSideDeclaration',33)]
        assert len([x for x in space[h,i] if x[0]<=start<end<=x[1]])==1
        assert all(z<=start or x>=end for x,z in old.get((h,i),[]))
        count['declarations']+=mid-start
        count['null contexts']+=2
        roles[typ]+=1
assert count=={'declarations':648,'null contexts':44}
assert sorted(roles.values())==[4,6,12]
baseline['remainingBytes']['extracted']-=692
baseline['remainingResolvedFeatures']-=692
baseline['newStampedFacePrefixBytes']=count
baseline['newStampedFacePrefixRecords']=roles
baseline['priorCountsSHA256']=sha256((p/'EXP1921/counts.json').read_bytes()).hexdigest()
baseline['deltaSHA256']=sha256(raw).hexdigest()
print(json.dumps(baseline,separators=(',',':'),sort_keys=True))
