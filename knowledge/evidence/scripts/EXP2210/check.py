from base64 import b64decode
from collections import defaultdict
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
results=[]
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
        id_hits=[q for q in names if q[3] in stamps]; exact=[q for q in id_hits if q[4] in stamps[q[3]]]
        P.append(dict(atom=owner['atom'],modifier=m,member=owner['member'],rfModifierNode=m in {k for a,z,k in seen},
                      rfModifierSeconds=len(stamps[m]),typedFaceNames=len(names),namedFaceOwnerIds=len({q[3] for q in names}),
                      idMatches=len(id_hits),exactFeatureSecond=len(exact),exactModifierSecond=sum(q[3]==m for q in exact),
                      faces=owner['faceCount'],digest=a['digest']))
    results.append(dict(h=h,c=c,config=r['cfg'],features=f,cmgr=r['cfgProof'],rfIndex=i,rfDigest=sha256(b).hexdigest(),
                        rfTypedNodes=len(seen),rfStampedIds=sum(bool(x)for x in stamps.values()),archive=P))
assert len(results)==2
print(json.dumps(results,sort_keys=True,separators=(',',':')))
