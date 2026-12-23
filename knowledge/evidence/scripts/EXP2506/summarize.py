import base64,hashlib,json,lzma,sys
from pathlib import Path

def summarize(b):
    raw=lzma.decompress(b);data=json.loads(raw);a=data['rows']
    assert not data['withheld']
    def cs(f):
        return sum(f(x) for x in a)
    within=[(x,y) for x in a for y in x['afterRoot']]
    for x in a:
        assert not x['collisionCount'] and not x['stageBaseCollisions'] and not x['stageRootCollision']
        assert x['uniqueInserted']==x['totals'][0] and not x['baseReuse'] and not x['repeatInsert']
        assert x['unionMax']==x['baseMax']+1+x['reservedStages']+x['uniqueInserted']
        assert x['missingCount']==x['baseMax']-x['baseNodes'] and not x['afterBaseGaps']
    return {'mode':data['mode'],'batch':data['batch'],'files':len(a),'prior':data['prior'],
            'proofSHA256':hashlib.sha256(raw).hexdigest(),'archiveSHA256':hashlib.sha256(b).hexdigest(),
            'archiveBytes':len(b),'blobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),
            'totals':[cs(lambda x:x['totals'][i]) for i in range(3)],
            'uniqueInserted':cs(lambda x:x['uniqueInserted']),'baseReuse':cs(lambda x:x['baseReuse']),
            'repeatInsert':cs(lambda x:x['repeatInsert']),'reservedStages':cs(lambda x:x['reservedStages']),
            'stageBaseCollisions':cs(lambda x:len(x['stageBaseCollisions'])),
            'stageRootCollisions':cs(lambda x:x['stageRootCollision']),
            'collisions':cs(lambda x:x['collisionCount']),'gaps':cs(lambda x:x['missingCount']),
            'postBaseGaps':cs(lambda x:x['afterBaseGaps']),'filesWithGaps':cs(lambda x:x['missingCount']>0),
            'excessWithoutPostBaseGap':cs(lambda x:x['excessWithoutPostBaseGap']),
            'insertStages':[[sum(y[2]==k for x,y in within)]+[sum(y[j] for x,y in within if y[2]==k) for j in (6,7,8)] for k in (0,1)],
            'examplePostToFailure':next(([x['h'][:8],y] for x,y in within if y[2]==0 and not y[7]),None),
            'exampleContiguousFailure':next(([x['h'][:8],y] for x,y in within if y[2]==0 and not y[6]),None)}

if __name__=='__main__':
    if sys.argv[1:] == ['--stdin']:
        print(json.dumps(summarize(base64.b64decode(sys.stdin.buffer.read(),validate=True)),separators=(',',':')))
    else:
        root=Path(sys.argv[1])
        names=['proof-original.json.xz']+[f'proof-net-{i}.json.xz' for i in range(4)]
        rows=[summarize((root/name).read_bytes()) for name in names]
        assert [(r['mode'],r['batch']) for r in rows]==[('original',0)]+[('net',i) for i in range(4)]
        print(json.dumps(rows,separators=(',',':')))
