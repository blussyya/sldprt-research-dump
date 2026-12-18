"""EXP-959. Check count agreement and candidate deviation bounds."""
from collections import Counter, defaultdict
import json
import lzma
from math import cos, pi
from pathlib import Path
import sys

rows=json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))


def group(key):
    out=defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def paired(group):
    sets=[r for r in group.values() if len(r)>1]
    return dict(multiple=len(sets),faces=sum(map(len,sets)),
                mixed=sum(len({v['sectors'] for v in r})>1 for r in sets))


def interval(r,n):
    return tuple(r*(1-cos(pi/i)) for i in (n,n-1))


def cite(by,label):
    out=Counter()
    contradictions=[]
    for unit,R in by.items():
        values=[(*interval(r[label],r['sectors']),r['face']) for r in R if r['sectors']>24]
        if len({(round(a,13),round(z,13)) for a,z,_ in values})<2:
            continue
        out['differentIntervals']+=1
        top=max(r[0] for r in values)
        bottom=min(r[1] for r in values)
        if top>=bottom:
            out['disjoint']+=1
            contradictions.append(dict(unit=unit,gap=top-bottom,faces=values))
    return dict(counts=out,disjoint=contradictions)


files=group(lambda r:r['file'])
bodies=group(lambda r:(r['file'],r['body']))
components=group(lambda r:(r['file'],tuple(r['component'])))
forms=('radius','normalRadius','chainRadius','chainNormalRadius')
print(json.dumps(dict(parts=len(files),faces=len(rows),components=len(components),
                      sameBody=paired(bodies),sharedRings=paired(components),
                      byPart={k:cite(files,k) for k in forms},
                      byBody={k:cite(bodies,k) for k in forms}),indent=2,sort_keys=True))
