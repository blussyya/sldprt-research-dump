"""EXP-362. Compare feature naming links across archives in one file."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,204,266,268)]
from feature_nodes import inputs,xml
from short_reference_prefixes import KEY, u16
from topology_naming_rows import indexed_seconds,naming

LINK=struct.Struct('<2H2I')
OTHER={'Config-N','VisualStates','DisplayLists','CMgr'}


def anchors(b,ids):
    for m in re.finditer(re.escape(KEY),b):
        p=m.start()-20
        if p<2 or p+38>len(b):
            continue
        first,second,kind=struct.unpack_from('<3I',b,p)
        if (first,second) not in ((1,0),(0xffffffff,0xffffffff)):
            continue
        if not 1<=kind<=4096 or u16(b,p+36):
            continue
        q=p+38
        while (x:=naming(b,q)) is not None:
            t,doc,ident,sec=x
            if ident in ids and 700_000_000<=sec<=2_000_000_000:
                yield p,q+4,t,doc,ident,sec
            q+=20


def main(root,maps,dest):
    totals=defaultdict(Counter)
    out=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        streams={s['type']:s for s in f['streams']}
        keyword=streams.get('KeyWords',streams.get('KeyWords__ZLB'))
        if keyword is None:
            continue
        names={(int(x.get('id')),x.get('Name')) for x in xml(keyword) if x.get('id') and x.get('Name')}
        ids={i for i,_ in names}
        stamped=set()
        source=set()
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            stamped.update((i,sec) for i,values in indexed_seconds(b,code,names).items() for sec in values)
            source.update((i,sec) for _,_,_,_,i,sec in anchors(b,ids))
        pool=source|stamped
        if not pool:
            continue
        for s in f['streams']:
            kind=s['type']
            if kind not in OTHER:
                continue
            b=s['data']
            c=totals[kind]
            c['archivesChecked']+=1
            witnesses=defaultdict(dict)
            for a,q,t,doc,i,sec in anchors(b,ids):
                c['localNamingRows']+=1
                if (i,sec) not in pool:
                    continue
                witnesses[t,doc][q]=(a,i,sec)
            matches=[]
            attested=set()
            for pair, ws in sorted(witnesses.items()):
                distinct={i for _,i,_ in ws.values()}
                if len(ws)<3 or len(distinct)<2:
                    continue
                c['localTagPairs']+=1
                mark=struct.pack('<2H',*pair)
                for m in re.finditer(re.escape(mark),b):
                    a=m.start()
                    if a+LINK.size>len(b):
                        continue
                    t,doc,i,sec=LINK.unpack_from(b,a)
                    item=i,sec
                    if item not in pool:
                        c['otherWithKnownID']+=i in ids
                        continue
                    c['matchedLinks']+=1
                    c['linksAtTopologyPrefix']+=a in ws
                    if a in ws:
                        attested.add((ws[a][0],a-4))
                    c['exactFeatureNodeSecond']+=item in stamped
                    c['matchesIndependentNamingRow']+=item in source
                    c['secondsMinusOneMatch']+=(i,sec-1) in pool
                    c['secondsPlusOneMatch']+=(i,sec+1) in pool
                    c['idPlusOneMatch']+=(i+1,sec) in pool
                    for shift in (-2,2):
                        p=a+shift
                        if 0<=p<=len(b)-LINK.size:
                            u,v,k,w=LINK.unpack_from(b,p)
                            c['shiftedTagAndLink']+=(u,v)==pair and (k,w) in pool
                    matches.append((a,i))
            matches.sort()
            if matches:
                c['streamsWithMatches']+=1
                positions,features=zip(*matches)
                steps=[positions[0],*(b-a for a,b in zip(positions,positions[1:]))]
                assert all(k>0 for k in steps[1:])
                out.append([sha,s['id'],code,kind,steps,features,sorted(attested)])
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(byStream=totals,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
