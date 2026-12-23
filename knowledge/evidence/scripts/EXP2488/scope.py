from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

S,R=map(Path,sys.argv[1:])
load=lambda p:json.loads(p.read_bytes())
q=load(S/'EXP2431/ledger.json');digest=sha256(R.read_bytes()).hexdigest()
assert q['rankSHA256']==digest and q['through']==2431
base=load(S/'EXP2417/ledger.json')
assert q['priorLedgerSHA256']==sha256((S/'EXP2417/ledger.json').read_bytes()).hexdigest()
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),*((n,'extractedDelta','ledger.json')for n in
    (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431))):
    for h,i,j,rows in load(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,z) for a,z,*_ in rows)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,z))
target=('crossArchiveNaming.storedSecond','crossArchiveNaming.featureClassTag')
raw=[r for r in load(R)['rows'] if r[-1]=='Config-N' and tuple(r[5:7])==target]
assert len(raw)==1127 and sum(r[4]-r[3] for r in raw)==12868
pick=[r for r in raw if r[4]-r[3] in (16,24)]
assert len(pick)==337
rows=[r for r in pick if not any(r[3]<z and a<r[4] for a,z in used[r[0],r[1]])]
orig=sorted(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
print(json.dumps(dict(rows=rows,baseline=[len(raw),12868],preOverlay=len(pick),orig=orig),separators=(',',':')))
