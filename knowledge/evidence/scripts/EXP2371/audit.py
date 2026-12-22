from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S, E, R = map(Path, sys.argv[1:4])
read = lambda p: json.loads(p.read_bytes())
H = sha256(R.read_bytes()).hexdigest()
P = (Path(sys.argv[4]) if len(sys.argv)>4 else S / 'EXP2363') / 'ledger.json'
prior = read(P)
base = prior['offsetNamespaces']
assert prior['through'] == 2363 and H == prior['rankSHA256']
assert base['extracted'] == 6620067 and base['ordinaryConfig'] == 782847
used = defaultdict(list)
for n, name, filename in (
    (2181, 'delta', 'delta-and-ledger.json'),
    *((n, 'extractedDelta', 'ledger.json')
      for n in (2283, 2289, 2297, 2317, 2329, 2345, 2351, 2355, 2361)),
):
    for h, i, j, rr in read(S / f'EXP{n}' / filename)[name]:
        assert j is None
        used[h, i].extend((a, b) for a, b, *_ in rr)
for h, i, j, rr in prior['extractedDelta']:
    assert j is None
    used[h, i].extend((a, b) for a, b, *_ in rr)
for n in (2186, 2194, 2198, 2215, 2236, 2243, 2250, 2253, 2262):
    for h, i, a, b, *_ in read(S / f'EXP{n}' / 'proposal.json'):
        used[h, i].append((a, b))
rank = {(h, i, a, b): (c, l, r, n) for h, i, c, a, b, l, r, n, k in read(R)['rows'] if k == 'Config-N'}
source = read(E / 'original.json')
proposal = read(E / 'proposal.json')
assert source['proposal'] == proposal
fences = ('indexedExternalDocument.configurationCString', 'indexedExternalDocument.shortClassTag')
proven = {(q['h'], q['i'], q['a'], q['z']): q for q in source['rows']}
field = {12: 'externalDocumentGap.savedFeatureIdLE32', 16: 'externalDocumentGap.savedFeatureSecondLE32'}
out = defaultdict(list)
pair = defaultdict(set)
for h, i, a, b, f, t, l, r, name, tail, digest in proposal:
    k = h, i, l, r
    c, n0, n1, end = rank[k]
    q = proven[k]
    assert 0 <= l <= a < b == a+4 <= r == l+30 <= end
    assert c == q['c'] == 15000 and t == 'outside'
    assert (name, tail) == (n0, n1) == fences and field[a-l] == f
    assert digest == q['byteDigest'] and len(digest) == 64
    assert q['cfg'] == 0 and q['sameNumberHeader'] and len(q['joint']) == 1
    assert q['exactRF'] == q['rfId'] == [q['joint'][0][0]]
    assert not any(q['shiftedFence'] + q['shiftedHeader'] + q['shiftedRF'])
    assert not any(a < y and m < b for m,y in used[h,i])
    used[h,i].append((a,b))
    pair[k].add(a-l)
    out[h,i].append([a,b,f,2368,'plain'])
assert set(pair) == set(proven) and all(ij == {12,16} for ij in pair.values())
rows = [[h, i, None, sorted(rr)] for (h,i),rr in sorted(out.items())]
count = sum(b-a for _,_,_,rr in rows for a,b,*_ in rr)
assert len(rows) == 2 and len(pair) == 206 and count == 1648
left = {**base, 'extracted': base['extracted'] - count, 'ordinaryConfig': base['ordinaryConfig'] - count}
print(json.dumps(dict(through=2371, offsetNamespaces=left, extractedDelta=rows,
                      rankSHA256=H, priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',', ':')))
