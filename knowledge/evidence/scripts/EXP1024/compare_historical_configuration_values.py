"""Compare checked design-table values with typed lengths in native archives."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

B = Path(__file__).resolve().parents[1]
for exp in ('EXP191','EXP195','EXP203'):
    sys.path.insert(0,str(B/exp))
from manager import headers, inputs, string
from parameters import keyword
from feature_nodes import candidates, features_tag

TARGET = '118a3cb0'
CFG = re.compile(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures')
WIDE = b'\xff\xfe\xff'
FIELD = bytes(7)+b'\x40'+bytes([255])*4+bytes(6)
EPS = 1e-10


def uniq(values):
    if values and all(values[0][1]==v for _,v in values):
        return values[0]


def run(root,maps,group_path,state_path):
    G = next(r for r in json.loads(lzma.decompress(group_path.read_bytes()))['rows']
             if r['file'].startswith(TARGET))
    H = {r['stream']:r for r in json.loads(lzma.decompress(state_path.read_bytes()))
         if r['file']==G['file']}
    for f in inputs(root,maps):
        if f['sha']==G['file']:
            break
    else:
        raise ValueError('Control part not found')
    b = f['streams'][G['stream']]['data']
    params, states = defaultdict(dict), defaultdict(dict)
    for p in G['parameters']:
        if not p.get('matches',{}).get('0'):
            continue
        name = string(b,p['nameAt'])[1].casefold()
        value, = struct.unpack_from('<d',b,p['valueAt'])
        key = p['feature'],name
        assert key not in params[p['nextLink']]
        params[p['nextLink']][key] = p['valueAt'],value
    for p in G['states']:
        assert p['flag']==p['tableFlag'] and p['feature'] not in states[p['config']]
        states[p['config']][p['feature']] = p['flag']
    valid_keys = set().union(*(set(x) for x in params.values()))
    S = {s['type']:s for s in f['streams']}
    manager_ids = {q[4] for q in headers(S['CMgrHdr2']['data'],f['version'])[0]}
    assert set(params)==manager_ids
    K = set(keyword(S.get('KeyWords',S.get('KeyWords__ZLB')))[0])
    results, counts = [], Counter()
    for s in f['streams']:
        m = CFG.fullmatch(s['name'])
        if not m:
            continue
        cfg = int(m[1])
        b = s['data']
        tag = features_tag(b)
        records = list(candidates(b,tag))
        lead = struct.pack('<H',tag)+WIDE
        vals = defaultdict(list)
        for j,(a,q,i,name) in enumerate(records):
            if (i,name) not in K:
                continue
            end = records[j+1][0] if j+1<len(records) else len(b)
            for mark in re.finditer(re.escape(lead),b[q:end]):
                at = q+mark.start()+2
                try:
                    z,k = string(b,at)
                except (AssertionError,IndexError,UnicodeDecodeError,struct.error):
                    continue
                key = i,k.casefold()
                p = z+len(FIELD)
                if key not in valid_keys or p+8>end or b[z:p]!=FIELD:
                    continue
                value, = struct.unpack_from('<d',b,p)
                if math.isfinite(value):
                    vals[key].append((p,value))
        typed = {k:u for k,v in vals.items() if (u:=uniq(v)) is not None}
        native = {v['id']:v['flag'] for v in H[s['id']]['rows']}
        tests = []
        for other,P in params.items():
            common = sorted(set(P)&set(typed))
            pairs = [(k,*typed[k],*P[k]) for k in common]
            differing = [(key,a,b,w-v) for key,a,w,b,v in pairs if abs(w-v)>EPS]
            comparable_states = [(i,x,states[other][i]) for i,x in sorted(native.items()) if i in states[other]]
            tests.append(dict(target=other,params=len(pairs),matched=len(pairs)-len(differing),
                              states=len(comparable_states),stateMatches=sum(x==y for _,x,y in comparable_states),
                              differences=differing))
        tests.sort(key=lambda q:(q['params']-q['matched'],q['states']-q['stateMatches']))
        best = tests[0]
        key = best['params']-best['matched'],best['states']-best['stateMatches']
        assert sum((q['params']-q['matched'],q['states']-q['stateMatches'])==key for q in tests)==1
        exact = [q['target'] for q in tests if q['params']==q['matched'] and q['states']==q['stateMatches']]
        live = cfg in manager_ids
        if live:
            assert exact==[cfg]
            counts['exactCurrent']+=1
        else:
            assert not exact
            assert {tuple(d[0]) for d in best['differences']}=={(23,'#b2'),(39,'#b1')}
            counts['historical']+=1
            counts['historicalWithAllThreeStates']+=best['stateMatches']==3
            counts['historicalWithStateConflicts']+=best['stateMatches']<best['states']
            counts['historicalAgreedParameters']+=best['matched']
            counts['historicalTestedParameters']+=best['params']
            counts['historicalAgreeingStates']+=best['stateMatches']
            counts['historicalTestedStates']+=best['states']
        counts['comparisons']+=len(tests)
        counts['scopes']+=1
        results.append(dict(config=cfg,stream=s['id'],managerListed=live,closest=best,
                            exact=exact,parameterOnlyTies=[q['target'] for q in tests
                            if q['params']==best['params'] and q['matched']==best['matched']]))
    print(json.dumps(dict(file=G['file'],counts=counts,rows=sorted(results,key=lambda r:r['config'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
