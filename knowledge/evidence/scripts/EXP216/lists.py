"""EXP-216. Walk the sketch's dimension lists before its relation lists."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,192,193,214):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import arrays,inputs,u16
from dimensions import dimension,object_tag
from relations import checks,relation
from virtual import recover

KNOWN={'sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist','sgPntLineDist',
       'sgLLDist','sgCircleDim','sgSameCircleDim','sgAnglDim'}


def dimension_list(b,p,code,stop,legacy_tail):
    n=u16(b,p)
    p+=2
    assert n<=1500, 'dimension count'
    rows=[]
    for _ in range(n):
        start=p
        p,tag,kind=object_tag(b,p)
        assert u16(b,p+4)>=0x8000, 'parameter back-reference'
        assert kind in KNOWN or kind is None, 'dimension class'
        a,o,q,_,typ,flag,_,slots=dimension(b,p,code,kind or 'sgAnglDim',allow_other_names=True)
        # The type word separates the observed short circle trailers, even for a repeat tag.
        circle=kind in ('sgCircleDim','sgSameCircleDim') or (kind is None and typ in (3,15))
        if (code>=8000 and not legacy_tail) or (code>=10000) or (code>=7000 and circle and not legacy_tail):
            tail=34
        else:
            tail=4 if circle else 10
        if not circle and kind!='sgAnglDim':
            assert b[q:q+4]==b'\x01\x00\x01\x00', 'dimension tail words'
        p=q+tail
        assert p<=stop, 'dimension after next sketch'
        rows.append([start,a,o,q,p,tag,kind,typ,flag])
    return p,rows


def relation_lists(b,p,code,stop):
    rels=[]
    for arity in (1,2,3):
        a=p
        n=u16(b,p)
        p+=2
        assert n<=2000, 'relation count'
        items=[]
        for _ in range(n):
            end,kind,off,handles=relation(b,p,code,arity)
            assert end<=stop, 'relation after next sketch'
            items.append([p,end,kind,off,handles])
            p=end
        rels.append([a,p,arity,items])
    assert p+12<=stop and b[p:p+10]==bytes(10), 'pattern trailer'
    assert u16(b,p+10)>=0x8000, 'next object tag'
    return p,rels


def walk(b,p,code,stop,legacy_tail=False):
    dims=[]
    for _ in range(4):
        a=p
        p,rows=dimension_list(b,p,code,stop,legacy_tail)
        dims.append([a,p,rows])
    assert any(x[2] for x in dims), 'all dimension counts empty'
    p,rel=relation_lists(b,p,code,stop)
    return p,dims,rel


def main(root,maps,dest):
    seen=set()
    by=defaultdict(Counter)
    geom=Counter()
    fails=Counter()
    raw=[]
    rejected=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        counts=by[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            base=list(arrays(b,code))
            more,_=recover(b,code,base)
            choices=sorted([*base,*(r for r,_,_ in more)],key=lambda r:r[0])
            for i,(a,z,points,lines,_,_) in enumerate(choices):
                stop=choices[i+1][0] if i+1<len(choices) else len(b)
                if z+38>=stop or b[z:z+30]!=bytes(30) or b[z+30:z+38]==bytes(8):
                    continue
                counts['candidates']+=1
                try:
                    p,dims,rel=walk(b,z+30,code,stop)
                except (AssertionError,IndexError,UnicodeError,struct.error) as e:
                    label=str(e) or 'relation framing'
                    fails[f'{code}/{label}']+=1
                    rejected.append([sha[:8],s['id'],a,z,label])
                    continue
                counts['walked']+=1
                counts['bytes']+=p-z-30
                counts['dimensions']+=sum(len(x[2]) for x in dims)
                counts['relations']+=sum(len(x[3]) for x in rel)
                counts['sketchesWithRelations']+=any(x[3] for x in rel)
                for _,_,arity,items in rel:
                    for _,_,kind,off,handles in items:
                        checks(b,points,lines,kind,handles,geom,arity)
                if 7000<=code<10000:
                    counts['shorterTailControl']+=1
                    try:
                        q,_,_=walk(b,z+30,code,stop,legacy_tail=True)
                        counts['shorterTailSameEnd']+=q==p
                    except (AssertionError,IndexError,UnicodeError,struct.error):
                        counts['shorterTailRejected']+=1
                try:
                    q,_=relation_lists(b,z+38,code,stop)
                    counts['skipDimensionsSameEnd']+=q==p
                except (AssertionError,IndexError,UnicodeError,struct.error):
                    counts['skipDimensionsRejected']+=1
                raw.append([sha,s['id'],a,z,p,dims,rel])
    data=json.dumps(sorted(raw),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(bySaveCode=by,geometry=geom,failures=fails,rejected=rejected,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
