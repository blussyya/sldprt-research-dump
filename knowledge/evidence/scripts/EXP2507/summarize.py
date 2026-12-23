import base64,hashlib,json,lzma,sys
from pathlib import Path

def summary(b):
    raw=lzma.decompress(b);data=json.loads(raw);a=data['rows']
    def cs(f):
        return sum(f(x) for x in a)
    assert all(x['deltaNew']==x['deltaExpected'] and not x['deltaMisordered'] and not x['deltaMissing'] and not x['deltaExtra'] for x in a)
    return {'mode':data['mode'],'batch':data['batch'],'files':len(a),'prior':data['prior'],
            'proofSHA256':hashlib.sha256(raw).hexdigest(),'archiveSHA256':hashlib.sha256(b).hexdigest(),
            'archiveBytes':len(b),'blobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),
            'baseUses':cs(lambda x:x['baseUses']),'baseKnown':cs(lambda x:x['baseKnown']),
            'baseMisordered':cs(lambda x:x['baseMisordered']),
            'baseWrongFiles':[[x['h'][:8],x['code'],x['baseKnown'],x['baseMisordered'],x['baseExamples'][0]] for x in a if x['baseMisordered']],
            'baseAbsent':cs(lambda x:len(x['baseAbsent'])),'deltaNew':cs(lambda x:x['deltaNew']),
            'deltaExpected':cs(lambda x:x['deltaExpected']),'deltaMisordered':cs(lambda x:x['deltaMisordered']),
            'deltaWrongFiles':cs(lambda x:bool(x['deltaMisordered'])),
            'deltaMissing':cs(lambda x:len(x['deltaMissing'])),'deltaExtra':cs(lambda x:len(x['deltaExtra']))}

if __name__=='__main__':
    if sys.argv[1:] == ['--stdin']:
        print(json.dumps(summary(base64.b64decode(sys.stdin.buffer.read(),validate=True)),separators=(',',':')))
    else:
        root=Path(sys.argv[1])
        names=['proof-original.json.xz']+[f'proof-net-{i}.json.xz' for i in range(4)]
        rows=[summary((root/name).read_bytes()) for name in names]
        assert [(r['mode'],r['batch']) for r in rows]==[('original',0)]+[('net',i) for i in range(4)]
        print(json.dumps(rows,separators=(',',':')))
