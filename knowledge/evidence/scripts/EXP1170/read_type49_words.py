"""Compare two native type-49 words with the stamped owner's feature kind."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import inputs,xml

WIDTH={39:2,40:2,44:2,46:2,47:2,48:2,49:2,72:1,74:1,77:1,78:1,81:3,83:3,100:2}


def main(root,maps,cand,nat,private):
    c=json.load(cand.open())['rows']
    n=json.load(nat.open())['rows']
    assert len(c)==len(n)
    K=defaultdict(list)
    for a,b in zip(c,n):
        assert (a['file'],a['stream'],a['at'])==(b['file'],b['stream'],b['at'])
        if a['outsideEnds']-a['keyAt']<8:continue
        tests=[]
        first={}
        for j,w in enumerate(b['tests']):
            hits=defaultdict(set)
            for x in w:
                t=x['nativeType'];wid=WIDTH.get(t)
                if not wid or a['outsideEnds']-a['keyAt']<4*wid:continue
                face=(x['nativeBody'],x['nativeFace'])
                for value in x['observedTuples']:
                    tup=tuple(map(int,value.split(':')))
                    if j==2 and t==49 and len(tup)==2:first.setdefault(face,set()).add(tup)
                    if len(tup)>=wid and tup[:wid]==tuple(a['words'][j][:wid]):hits[t].add(face)
            tests.append(hits)
        H=tests[2].get(49)
        if H:
            K[a['file']].append((a,H,first,set(tests[2]),any(tests[j]for j in (0,1,3,4))))
    byKind=Counter(); byCode=Counter(); C=Counter(); out=[]
    for f in inputs(root,maps):
        h=f['sha']
        q=K.pop(h,[])
        if not q:continue
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        kinds=defaultdict(set)
        for e in xml(kw):
            if not e.get('id') or not e.get('Name'):continue
            kinds[int(e.get('id'))].add(e.tag.rsplit('}',1)[-1])
        for a,H,first,types,shift in q:
            C['tuples']+=1
            C['shiftAlsoMatches']+=shift
            C['otherTypeAlsoMatches']+=len(types)>1
            if shift or len(types)>1:continue
            C['verified']+=1
            C['firstWordMultipleFaces']+=len(first)>1
            C['fullPairMultipleFaces']+=len(H)>1
            C['fullPairUniqueWhereFirstAmbiguous']+=len(H)==1<len(first)
            C['fullPairUnique']+=len(H)==1
            C['firstWordUnique']+=len(first)==1
            read=sorted(kinds[a['owner']])
            byKind['|'.join(read)]+=1
            byCode[a['code']]+=1
            row=[h[:8],a['stream'],a['code'],a['keyAt'],a['owner'],
                 a['words'][2][:2],len(first),sorted(H),read]
            if private:
                row.append(a['stamp'])
            out.append(row)
    assert not K
    print(json.dumps(dict(counts=C,byFeatureKind=byKind,byVersion=byCode,rows=sorted(out)),indent=1,sort_keys=True))


if __name__=='__main__':
    args=sys.argv[1:]
    private='--private-stamps' in args
    main(*map(Path,[x for x in args if x!='--private-stamps']),private)
