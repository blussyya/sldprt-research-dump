"""EXP-535. Compare component release codes with their configuration ghost headers."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (179,183)]
from arrays import inputs,u32
from config import second,walk


def report(root,maps,source):
    wanted=defaultdict(list)
    for d,i,c,a,z,route,gid,v in json.loads(lzma.decompress(source.read_bytes())):
        if v is not None:
            wanted[d].append((i,c,a,z,v))
    groups=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        sha,c=f['sha'],f['version']
        if not (work:=wanted.pop(sha,[])):
            continue
        d=sha[:8]
        g=groups[c]
        configs={}
        by_id={s['id']:s for s in f['streams']}
        for s in f['streams']:
            b,i=s['data'],s['id']
            if s['type']!='Config-N':
                continue
            if b[:14]!=b'\xff\xff\x01\x00\x08\x00moPart_c':
                continue
            spans=[]
            try:
                p=second(b,u32(b,14))
                walk(b,p,c,spans,d,i)
            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                g['configurationHeaderRejected']+=1
                continue
            x,z,_,code,high=next(r for r in spans if r[2]=='ghostHeader')
            configs[s['name'].rsplit('/',1)[0],s['name'].rsplit('/',1)[-1]]=(i,x,code,u32(b,x+4))
        for i,cc,a,z,v in work:
            assert cc==c
            g['components']+=1
            g['matchesFile']+=int(v==c)
            name=by_id[i]['name']
            folder,short=name.rsplit('/',1)
            assert short.endswith('-ResolvedFeatures')
            key=folder,short.removesuffix('-ResolvedFeatures')
            if key not in configs:
                # CFB puts the named configuration and its sibling streams together.
                # Do not fall back to an arbitrary same-name configuration.
                g['noPairedConfigurationHeader']+=1
                continue
            j,p,ver,shift=configs[key]
            g['checkedConfiguration']+=1
            g['matchesConfiguration']+=int(v==ver)
            g['shiftedConfigurationMatches']+=int(v==shift)
            g['fileDisagreementExplained']+=int(v!=c and v==ver)
            g['sourceVersionDiffersFromFile']+=int(ver!=c)
            rows.append([d,i,a,j,p,c,v,ver])
    assert not wanted
    return dict(totals=sum(groups.values(),Counter()),byCode=groups,rows=sorted(rows))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
