import base64,collections,hashlib,json,lzma,sys
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def summary(b):
    raw=lzma.decompress(b);data=json.loads(raw);a=data['rows']
    targets=collections.Counter();relations=collections.Counter();old=collections.Counter()
    for x in a:
        assert not x['targetIdentityMixed'] and not x['mixedType']
        assert len(x['fieldTargetDigest'])==len(x['tagSiteDigest'])==64
        assert x['fieldTargetKinds']>=len(x['targets'])
        assert set(x['targets'])==set(x['targetExamples'])
        for k,v in x['targetExamples'].items():
            n,name,tag=k.split(':')
            assert (int(n),name,int(tag))==(v[6],v[7],v[10])
            assert v[9]-v[8] in (2,4)
            assert int(tag) in (0,1)
        assert sum(x['targets'].values())==sum(x['relations'].values())
        assert sum(x['oldTags'].values())==sum(v for k,v in x['targets'].items() if not k.startswith('0:'))
        targets.update(x['targets']);relations.update(x['relations']);old.update(x['oldTags'])
    tab=collections.defaultdict(dict)
    for key,v in targets.items():
        n,name,tag=key.split(':');tab[int(n),name][int(tag)]=v
    assert all(len(v)==1 for v in tab.values()) and set(tab[0,'NULL'])=={1}
    return {'mode':data['mode'],'batch':data['batch'],'files':len(a),'prior':data['prior'],'proofSHA256':sha(raw),
            'archiveSHA256':sha(b),'archiveBytes':len(b),'blobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),
            'types':[[n,t,v] for (n,t),v in sorted(tab.items())],
            'relations':dict(sorted(relations.items())),'oldTags':dict(sorted(old.items())),
            'identityMixed':sum(x['targetIdentityMixed'] for x in a)}
def aggregate(rows):
    assert [(x['mode'],x['batch']) for x in rows]==[('original',0)]+[('net',i)for i in range(4)]
    def merge(groups):
        m=collections.defaultdict(collections.Counter)
        for g in groups:
            for n,t,v in g['types']:
                m[n,t].update({int(k):q for k,q in v.items()})
        return m
    original=merge(rows[:1]);net=merge(rows[1:]);both=merge(rows)
    assert all(len(v)==1 for v in both.values())
    assert net.keys()<=original.keys()
    predicted=sum(sum(v.values()) for k,v in net.items() if set(v)==set(original[k]))
    totalNet=sum(sum(v.values())for v in net.values())
    assert predicted==totalNet
    return {'batches':rows,'targetTable':[[n,t,dict(v)]for (n,t),v in sorted(both.items())],
            'heldout':{'sharedTargetKinds':len(net),'originalOnly':[[n,t]for n,t in sorted(original.keys()-net.keys())],
                       'predictedTagSites':predicted,'totalTagSites':totalNet},
            'totalTagSites':sum(sum(v.values())for v in both.values())}
if __name__=='__main__':
    if sys.argv[1:]==['--stdin']:
        print(json.dumps(summary(base64.b64decode(sys.stdin.buffer.read(),validate=True)),sort_keys=True,separators=(',',':')))
    else:
        d=Path(sys.argv[1])
        paths=['proof-original.json.xz']+[f'proof-net-{i}.json.xz'for i in range(4)]
        print(json.dumps(aggregate([summary((d/p).read_bytes()) for p in paths]),sort_keys=True,separators=(',',':')))
