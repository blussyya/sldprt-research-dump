from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,sys

mode=sys.argv[1]
rows=json.load(sys.stdin)
prior=json.load(lzma.open(sys.argv[2]))
C=defaultdict(Counter)
out=[]
edges,vertices={},{}
links={}
def match(seen,k,v):
    assert k not in seen or seen[k]==v
    seen[k]=v
if mode=='net':
    for r,p in zip(rows,prior,strict=True):
        q=r.pop('precision')
        assert r==p
        if not q: continue
        assert len(q)==len(r['edges'])
        h,c=r['h'],r['code']
        for w,z in zip(q,r['edges'],strict=True):
            e,b,_,trims=z
            assert (w['edge']['id'],w['body'])==(e,b)
            assert {a['fin'] for a in w['vertices']}=={a[0] for a in trims}
            links[h,e]=w
            out.append([h,c,r['expandedDigest'],w])
    truth=json.load(open(sys.argv[3]))['results']
    for r in truth:
        w=links[r['file'],r['edge']]
        assert w['edge']['bits']==r['storedEdgeTolerance'] and w['edge']['kind']=='positive'
        observed={v['precision']['id']:v['precision']['bits'] for v in w['vertices']}
        assert all(observed[q[1]]==q[3] for q in r['vertices'])
    assert len(rows)==1000 and len(out)==27
else:
    for r,p in zip(rows,prior,strict=True):
        for a in r['finsWithAlternative']:
            w=a[-1].pop('precision')
            assert w['body']==r['body'] and w['edge']['id']==a[0] and w['vertices'][0]['fin']==a[1]
            if a[-1]['primary']: scope='non-null primary'
            else: scope='mapped null primary pointer'
            out.append([r['h'],r['code'],w['edge']['expandedDigest'],w,scope])
        assert r==p
    assert len(out)==58
for h,c,d,w,*s in out:
    q=w['edge']; k=(h,d,q['id'])
    if k not in edges: C[c]['unique EDGE '+q['kind']]+=1
    match(edges,k,q)
    C[c]['trim-or-edge records']+=1
    for t in w['vertices']:
        C[c]['FIN endpoint reference uses '+t['status']]+=1
        if t['pointBound']:C[c]['POINT-bound endpoint uses']+=1
        v=t['precision']
        if not v:continue
        C[c]['VERTEX field uses '+v['kind']]+=1
        k=(h,v.get('expandedDigest',d),v['id'])
        if k not in vertices:C[c]['unique VERTEX '+v['kind']]+=1
        match(vertices,k,v)
def digest(raw):return sha256(json.dumps(raw,separators=(',',':'),sort_keys=True).encode()).hexdigest()
print(json.dumps({'byCode':dict(C),'uniqueEdges':len(edges),'uniqueVertices':len(vertices),'priorComparisonSHA256':digest(rows),'records':out},separators=(',',':')))
