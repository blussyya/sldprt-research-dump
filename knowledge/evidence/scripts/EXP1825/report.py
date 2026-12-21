import json,lzma,subprocess,sys,tempfile
from pathlib import Path
p,s=map(Path,sys.argv[1:])
data=json.load(sys.stdin); hits=[]
for r in data:
    for f in r['finsWithAlternative']:
        q=f[-1].get('peerGeometry')
        if q and 'dummyAudit' in q:
            hits.append(q.pop('dummyAudit'))
assert len(hits)==1 and len(hits[0])==4
with tempfile.TemporaryDirectory() as t:
    a=Path(t)/'prior.json'
    a.write_bytes(lzma.decompress((s/'EXP1788/proof.json.xz').read_bytes()))
    check=subprocess.check_output([sys.executable,'-B',str(p/'check.py'),str(a)],input=json.dumps(data).encode())
    assert check==(p/'proof.json').read_bytes()
assert any(r['edge']==705 and r['mate']==695 for r in hits[0])
print(json.dumps(hits[0],separators=(',',':'),sort_keys=True))
