from base64 import b64decode
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,lzma,sys
S=Path(sys.argv[1]);sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body,clock,candidates,features_tag
prior=json.load(lzma.open(S/'EXP2048/census.json.xz'))
old={x['h']:x for x in prior['rows']}
features={x['h']:x for x in json.load(open(sys.argv[3]))['rows']}
indexed=defaultdict(list)
for h,i,*r in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    indexed[h,i].append(r)
results=[]; allGroups=[]
for r in json.load(open(sys.argv[2]))['rows']:
    h=r['h'];i,b=r['rf'];b=b64decode(b);c=r['code']
    E={(a,z,k):(q,p,t,e,n)for a,z,q,p,t,e,k,n,*_ in indexed[h,i]}
    seen=set();stamps=defaultdict(set)
    for a,z,k,name in candidates(b,features_tag(b)):
        if (a,z,k) not in E:continue
        q,p,t,e,n=E[a,z,k]
        v,err=body(b,z,len(b),c)
        assert v==[q,p,t,e,n] and not err
        seen.add((a,z,k))
        sec=clock(b,t+46)
        if 700000000<=sec<=2200000000:
            stamps[k].add(sec)
    assert seen==E.keys()
    assert r['cfgProof']==old[h]['cfgProof']
    f=features[h];P=[]
    for a,p in zip(r['local'],old[h]['local'],strict=True):
        names=a.pop('names')
        assert a==p and len(a['scope']['bodies'])==1
        owner=a['scope']['bodies'][0];m=owner['modifier']; bid=owner['id']
        assert all(row[0]==bid for row in names)
        id_hits=[q for q in names if stamps.get(q[3])]; exact=[q for q in id_hits if q[4] in stamps[q[3]]]
        for fid in sorted({q[3] for q in id_hits}):
            hit=[q for q in id_hits if q[3]==fid]
            native=Counter(q[4] for q in hit)
            dist=Counter({d:sum(n for v,n in native.items() for t in stamps[fid] if v-t==d)
                          for d in {v-t for v in native for t in stamps[fid]}})
            allGroups.append(dict(h=h,atom=owner['atom'],feature=fid,rows=len(hit),native=len(native),
                                  rf=len(stamps[fid]),dist=dist))
        P.append(dict(atom=owner['atom'],modifier=m,member=owner['member'],rfModifierNode=m in {k for a,z,k in seen},
                      rfModifierSeconds=len(stamps[m]),typedFaceNames=len(names),namedFaceOwnerIds=len({q[3] for q in names}),
                      idMatches=len(id_hits),exactFeatureSecond=len(exact),exactModifierSecond=sum(q[3]==m for q in exact),
                      faces=owner['faceCount'],digest=a['digest']))
    results.append(dict(h=h,c=c,config=r['cfg'],features=f,cmgr=r['cfgProof'],rfIndex=i,rfDigest=sha256(b).hexdigest(),
                        rfTypedNodes=len(seen),rfStampedIds=sum(bool(x)for x in stamps.values()),archive=P))
assert len(results)==2
g=[]
for L in allGroups:
    dist=L['dist']; peers=[r for r in allGroups if r['feature']!=L['feature'] or r['h']!=L['h']]
    best=max(dist.values())
    g.append(dict(**{k:v for k,v in L.items() if k!='dist'},
                  distinctOffsets=len(dist),largestWithinOffset=best,fullOffsets=sum(v==L['rows'] for v in dist.values()),
                  peerOffsetRows=[sum(r['dist'].get(d,0)for d in dist) for r in peers],
                  fixedEpochRows=[dist[d] for d in (0,11644473600,-11644473600,315532800,-315532800)]))
print(json.dumps(dict(groups=g,files=len(results),combinedFeatureRows=sum(r['rows'] for r in allGroups)),
                 sort_keys=True,separators=(',',':')))
