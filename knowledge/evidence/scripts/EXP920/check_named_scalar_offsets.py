"""EXP-920. Compare the short scalar offsets with nonzero independent dimension labels."""
from pathlib import Path
from collections import Counter, defaultdict
import bisect
import json
import math
import struct
import sys

P=Path(__file__).resolve().parents[1]
for d in (183,192,195):
    sys.path.insert(0,str(P/f'EXP{d}'))
from parameters import candidates,features_tag,inputs,keyword,short,NUMBER

TRIALS=(-4,-2,0,2,4,6,8,10,12,14)


def inspect(root,maps):
    totals={}
    located=[]
    parts=0
    for f in inputs(root,maps):
        parts+=1
        code=f['version']
        W=defaultdict(set)
        for s in f['streams']:
            if s['type'].startswith('KeyWords'):
                _,words=keyword(s)
                for k,v in words.items():
                    W[k].update(v)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            tag=features_tag(b)
            F=list(candidates(b,tag))
            if not F:
                continue
            starts=[q[0]for q in F]
            c=totals.setdefault(code,dict(raw=0,scoped=0,independent=0,hits=Counter(),
                                         groups=defaultdict(Counter),files=defaultdict(set)))
            for a,nameEnd,nominal,n in short(b,tag,code):
                c['raw']+=1
                i=bisect.bisect_right(starts,a)-1
                if i<0:
                    continue
                f0=F[i]
                if nominal-f0[0]>50000:
                    continue
                c['scoped']+=1
                terms=W.get(n+'@'+f0[3])
                if not terms or len(terms)!=1:
                    continue
                literal,=terms
                mark=NUMBER.fullmatch(literal)
                if not mark:
                    continue
                _,v,d=mark.groups()
                value=float(v.replace(',','.'))
                if abs(value)<1e-6:
                    continue
                c['independent']+=1
                scales=[math.pi/180]if d else [1.,.001,.0254,.01]
                expected=[value*x for x in scales]
                variants={}
                for shift in TRIALS:
                    q=nominal+shift
                    if q<nameEnd+12 or q+8>len(b):
                        continue
                    obs=struct.unpack_from('<d',b,q)[0]
                    if math.isfinite(obs) and any(abs(obs-x)<=max(5e-13,abs(x)*1e-12)for x in expected):
                        variants[shift]=q
                if len(variants)!=1:
                    c['hits']['none' if not variants else 'ambiguous']+=1
                    continue
                (shift,q),=variants.items()
                c['hits'][str(shift)]+=1
                c['files'][str(shift)].add(f['sha'])
                prefix=q-nameEnd-12
                all_zero=b[nameEnd+12:q]==bytes(prefix)
                key='zeroPrefix' if all_zero else 'otherPrefix'
                c['groups'][str(shift)][f'{key}:{prefix}']+=1
                if shift==4 and all_zero and prefix==6:
                    located.append(dict(file=f['sha'],stream=s['id'],save=code,owner=f0[2],name=n,
                                        record=a,nominalAt=nominal,valueAt=q))
    for row in totals.values():
        row['files']={a:len(b)for a,b in row['files'].items()}
    return dict(parts=parts,version=totals,
                positiveLongPrefix=sorted(located,key=lambda r:(r['file'],r['stream'],r['record'])))


if __name__=='__main__':
    print(json.dumps(inspect(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
