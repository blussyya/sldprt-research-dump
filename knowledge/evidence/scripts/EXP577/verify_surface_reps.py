"""EXP-577. Verify stream digests and retain ranges without string contents."""
import hashlib
import json
import lzma
import sys
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs


def main(root,maps,results,target):
    reports={(x['digest'],x['stream']):x for x in json.loads(results.read_text())}
    records=[]
    row_info=[]
    C=Counter()
    for f in inputs(root,maps):
        sha,code=f['sha'][:8],f['version']
        for s in f['streams']:
            if s['type']!='Config-N-DownstreamIdData':
                continue
            key=sha,s['name']
            if key not in reports:
                C['unlistedStreams']+=1
                continue
            r=reports[key]
            b=s['data']
            assert len(b)==r['length']
            assert hashlib.sha256(b).hexdigest()==r['streamSHA256']
            C['digestVerified']+=1
            chosen=r['selected']
            cover=r['fields']
            if chosen is not None:
                assert cover[0][0]==36 and cover[-1][1]==r['stop']
                assert all(a<z==x for (a,z,_),(x,_,_) in zip(cover,cover[1:]))
                assert not any(t['closed'] and t['firstIsDeclaration'] for t in r['shiftControls'].values())
                summary=next(t for t in r['tries'] if t['variant']==chosen)
                assert summary['baseObjects']==r['count'] and summary['full']
                assert summary['unresolvedInternal']==0
                records.append([sha,s['id'],cover])
                C['checkedSpans']+=len(cover)
                C['coveredBytes']+=r['stop']-36
                C['closedStreams']+=1
                C['surfaceObjects']+=summary['surfaceObjects']
                C['surfaceObjectsAgainstCount']+=summary['baseObjects']
                C['sameShortFeatureLink']+=summary['matchedLinks']
            row_info.append(dict(digest=sha,id=s['id'],partCode=code,length=len(b),end=r['stop'],
                                 expectedCount=r['count'],selected=chosen,tries=r['tries'],
                                 shiftControls=r['shiftControls']))
    raw=json.dumps(sorted(records),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=C,files=sorted(row_info,key=lambda v:(v['digest'],v['id'])),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
