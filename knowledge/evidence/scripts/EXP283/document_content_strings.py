"""EXP-283. Walk the single-configuration document content layout."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (191, 203)]
from feature_nodes import history, inputs, xml
from manager import headers, string, u32

CLASS = bytes.fromhex('ffff01000e00')+b'moBCModeInfo_c'
MARK = bytes.fromhex('fffeff')
GAP = (10,0,4,0,4,4,31,0,16,12,4,24,8,12,8)
CONFIG = (0,2,4,5,6,8,10,11,12,13,14)


def walk(b,start,gap):
    q = start
    result = []
    for n in gap:
        a = q+n
        if not b.startswith(MARK,a) or a+4>len(b):
            return a,result
        try:
            q,text = string(b,a)
        except (AssertionError,IndexError,UnicodeError,struct.error):
            return a,result
        result.append((a,q,text))
    return q,result


def main(root,maps,out):
    by_code = defaultdict(Counter)
    rejects = []
    records = []
    for f in inputs(root,maps):
        d,code = f['sha'],f['version']
        c = by_code[code]
        S = {s['type']:s for s in f['streams']}
        s = S.get('SwDocContentMgrInfo')
        if s is None:
            continue
        b,i = s['data'],s['id']
        c['streams'] += 1
        c['streamBytes'] += len(b)
        assert b.startswith(CLASS)
        a,first = string(b,len(CLASS))
        q,second = string(b,a+4)
        cfg,_ = headers(S['CMgrHdr2']['data'],code)
        labels = {v[6]:v[4] for v in cfg}
        keys = S.get('KeyWords',S.get('KeyWords__ZLB'))
        keywords = {e.get('Name') for e in xml(keys) if e.get('Name')}
        _,dates = history(S['History'])
        slot = u32(b,q+2)
        cnt = u32(b,q+6)
        c['emptyInitialStrings'] += not first and not second
        c['timeWordInClockWindow'] += 700_000_000<=u32(b,a)<=2_000_000_000
        c['timeWordMatchesHistory'] += u32(b,a) in dates
        c['leadingWordCountsKnownConfigurations'] += cnt==len(cfg)
        e,rs = walk(b,q,GAP)
        c['firstNameInConfigurationHeader'] += bool(rs) and rs[0][2] in labels
        c['adjacentWordEqualsFirstNameId'] += bool(rs) and labels.get(rs[0][2])==slot
        if len(rs)!=len(GAP) or e+4!=len(b) or not labels:
            rejects.append([d[:8],i,code,len(b),len(rs),e])
            continue
        if len({rs[j][2] for j in CONFIG})!=1 or rs[0][2] not in labels:
            rejects.append([d[:8],i,code,len(b),len(rs),e])
            continue
        c['complete'] += 1
        c['completeBytes'] += len(b)
        c['configurationStrings'] += len(CONFIG)
        c['oneFeatureName'] += rs[1][2] in keywords
        c['secondFeatureName'] += rs[9][2] in keywords
        c['bothFeatureNames'] += rs[1][2] in keywords and rs[9][2] in keywords
        c['trailerZero'] += b[e:e+4]==bytes(4)
        c['string7Empty'] += not rs[7][2]
        for delta in (-2,2):
            p0,r0 = walk(b,q+delta,GAP)
            c[f'wholeWalkShift{delta}'] += p0+4==len(b) and len(r0)==len(GAP)
        records.append([d,i,code,len(b),a,q,slot,cnt,e,
                        [[x,y,'configurationName' if j in CONFIG else
                          'featureName' if j in (1,9) and n in keywords else
                          'stringUnknown'] for j,(x,y,n) in enumerate(rs)]])
    total = Counter()
    for c in by_code.values():
        total.update(c)
    data = json.dumps(sorted(records),separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=total,byCode=by_code,rejected=sorted(rejects),
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
