"""Compare every source row with the pinned endpoint proof before emitting counts."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,lzma,sys

p=Path(sys.argv[1])
old=json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((p/'EXP1589').glob('proof.part??.xz')))))
cur=json.load(sys.stdin)
assert len(old)==len(cur)==1214
by=defaultdict(Counter)
sub=defaultdict(Counter)
cases=[]
geom=Counter()
for a,b in zip(cur,old,strict=True):
    sig=a.pop('cellDigest')
    witness=a.pop('cellWitness')
    counts=a.pop('cellCounts')
    assert a==b
    assert counts.get('literal exact control',0)==a['endpoints']['exact']
    assert counts.get('literal mismatch excludes',0)+counts.get('literal mismatch overlaps',0)==a['endpoints']['off']
    n=a['endpoints']['exact']+a['endpoints']['off']
    assert counts.get('two endpoint equation excludes',0)+counts.get('two endpoint equation overlaps',0)==n//2
    assert not n%2
    assert len(sig)==64
    by[a['group']].update(counts)
    sub[(a['group'],a['code'])].update(counts)
    geom[(a['group'],a['code'])]+=1
    if witness:cases.append([a['h'],a['group'],a['config'],a['code'],sig,witness,counts])
expected={'original':(28527,16153,12770,7997,169),'net':(71076,7891,20557,5875,244)}
for g,k in expected.items():
    c=by[g]
    assert tuple(c[s] for s in ['literal exact control','literal mismatch excludes','literal mismatch overlaps',
        'two endpoint equation excludes','two endpoint exclusion despite both single overlaps'])==k
    assert c['referenced POINT back-link agrees']==sum(k[:3]) and not c.get('referenced POINT back-link not checked as reciprocal',0)
out=dict(counts=by,subgroups=[[g,c,geom[g,c],n] for (g,c),n in sorted(sub.items())],
       referenceEXP1589RowsEqual=len(cur),sourceCaseDigest=sha256(json.dumps(cases,separators=(',',':'),sort_keys=True).encode()).hexdigest(),
       witnesses=[next(x[:6] for x in cases if x[1]==g and k in x[5]) for k in ('single','pair','pairOnly') for g in ('original','net')])
print(json.dumps(out,separators=(',',':'),sort_keys=True))
