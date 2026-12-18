"""EXP-845. Label the four names only where the earlier topology verifies them."""
import json
from pathlib import Path
import sys


def main(archive,native,out):
    A={q['file'][:8]:q for q in json.loads(archive.read_bytes())}
    N=json.loads(native.read_bytes())
    fields=[]
    for p in N:
        case=A[p['file']]
        s,=p['states']
        assert case['stream']==p['stream'] and case['owner']==p['feature']
        assert len(case['rows'])==len(s['named'])
        for raw,w in zip(case['rows'],s['named']):
            assert raw['row']==w['row']
            if w['earlier'] is None:
                continue
            assert w['direction'] in ([True,False],[False,True])
            if w['direction'][0]:
                keys=('positiveFinKey','negativeFinKey','startFaceKey','endFaceKey')
            else:
                keys=('negativeFinKey','positiveFinKey','endFaceKey','startFaceKey')
            for i,(at,_,__,___,____) in enumerate(raw['names']):
                fields.append([p['file'],p['stream'],at+12,at+16,'namedFillet.nativeFaceStamp'])
                fields.append([p['file'],p['stream'],at+16,at+20,'namedFillet.'+keys[i]])
    assert len(fields)==832==len(set(map(tuple,fields)))
    out.write_text(json.dumps(dict(fields=sorted(fields)),separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
