import base64,collections,hashlib,json,lzma,sys
from pathlib import Path

def summary(b):
    raw=lzma.decompress(b)
    j=json.loads(raw)
    a=j['rows']
    assert len(a)==250 and not j['withheld']
    assert all(all(x['roles']) and x['currentMatch'] and x['uniqueCurrent'] for x in a)
    assert all(not x['countCounterexamples'] and not x['overHighest'] for x in a)
    def cs(f):
        return sum(f(x) for x in a)
    def field_stats(key):
        return [[sum(x[key][i][k] for x in a) for k in (0,1)]+[
            max((v[2] for x in a if (v:=x[key][i])[2] is not None),default=0)] for i in range(3)]
    def tally(f):
        return dict(sorted(collections.Counter(map(f,a)).items()))
    return {'batch':j['batch'],'proofSHA256':hashlib.sha256(raw).hexdigest(),
            'archiveSHA256':hashlib.sha256(b).hexdigest(),'archiveBytes':len(b),
            'blobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),
            'codes':tally(lambda x:x['code']),'rootWidths':tally(lambda x:x['root'][1]-x['root'][0]),
            'stageRootMatches':cs(lambda x:bool(x['rootInStage'])),
            'baseRootMatches':cs(lambda x:bool(x['rootInBase'])),
            'liveRootMatches':cs(lambda x:len(x['rootLive'])),
            'indexGaps':cs(lambda x:x['baseMax']!=x['baseNodes']),
            'currentDistinct':cs(lambda x:x['world'][1]!=x['world'][2]),
            'emptyBodyless':cs(lambda x:x['bodylessAll']),
            'emptyRows':[x['h'][:8] for x in a if x['bodylessAll']],
            'rootEqualsHighest':cs(lambda x:x['root'][2]==x['world'][1]),
            'rootFirstMax':max(x['root'][2] for x in a),
            'increases':cs(lambda x:len(x['increases'])),
            'increasingFiles':cs(lambda x:bool(x['increases'])),
            'mainStats':field_stats('mainCounts'),'forkStats':field_stats('forkCounts'),
            'currentShift':cs(lambda x:sum(y[1] for y in x['currentShift'])),
            'rootShifts':[cs(lambda x:sum(y[i] for y in x['rootShifts'])) for i in (1,2,3)]}

if __name__=='__main__':
    if sys.argv[1:] == ['--stdin']:
        print(json.dumps(summary(base64.b64decode(sys.stdin.buffer.read(),validate=True)),separators=(',',':')))
    else:
        root=Path(sys.argv[1])
        rows=[summary((root/f'proof-{i}.json.xz').read_bytes()) for i in range(4)]
        assert [r['batch'] for r in rows]==list(range(4))
        print(json.dumps(rows,separators=(',',':')))
