"""Compare repeated display-prefix words with independently indexed dimensions."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,195)]
from arrays import inputs
from parameters import CONFIG, ID, candidates, database, features_tag, headers, keyword, short

D=struct.Struct('<d')
BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)


def main(root,maps,prefixes):
    K=defaultdict(list)
    for a in json.loads(prefixes.read_text())['rows']:
        if a[8] or 63 in a[10]:
            K[a[0],a[1]].append(a)
    C=Counter(); rows=[]; offsets=Counter()
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version']
        if not any(key[0]==h for key in K):
            continue
        ss={s['type']:s for s in f['streams']}
        k=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        if k is None:
            continue
        keys,_=keyword(k)
        annotation=defaultdict(set)
        try:
            active,=[r[4]for r in headers(ss['CMgrHdr2']['data'],c)[0]if r[3]]
            if s:=ss.get('PMISemanticDataDB'):
                for x in database(s,Counter())[0].values():
                    if b'cadText' not in x or len(x[b'dimItems'])!=1:
                        continue
                    v=x[b'dimItems'][0]
                    if b'value' in v and b'dimSubType'in v:
                        label=x[b'cadText'].decode()
                        ident=ID.fullmatch(x[b'iDString'])
                        if ident and int(ident[1])>0:
                            annotation[label].add((v[b'value'], int(ident[1])))
        except BAD:
            active=None
            annotation.clear()
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (batch:=K.pop((h,i),None)):
                continue
            tag=features_tag(b)
            F=sorted((p,owner,n)for p,_,owner,n in candidates(b,tag)if (owner,n)in keys)
            starts=[q[0]for q in F]
            scalar={a:(p,n)for p,_,a,n in short(b,tag,c)}
            cfg=CONFIG.fullmatch(s['name'])
            live=cfg is not None and int(cfg[1])==active
            for a0 in batch:
                a,z,selector=a0[3],a0[4],a0[7]
                C['records']+=1
                C['active']+=live
                p,n=scalar[a]
                j=bisect_left(starts,p)-1
                if j<0:
                    continue
                label=n+'@'+F[j][2]
                v=D.unpack_from(b,a)[0]
                if not math.isfinite(v)or not 1e-8<=abs(v)<=1000 or v in (-1,1):
                    continue
                if not(a0[8] and live):
                    continue
                known={ident for y,ident in annotation.get(label,())if y==v}
                if len(known)!=1:
                    continue
                ident,=known
                C['exactScalarAndAnnotation']+=1
                C['sameEndInteger']+=selector==ident
                C['zerosAfterF64']+=b[a+8:a+11]==bytes(3)
                C['idAt11']+=b[a+11:a+15]==struct.pack('<I',ident)
                C['idAt11AndZeros']+=b[a+11:a+15]==struct.pack('<I',ident) and b[a+8:a+11]==bytes(3)
                P=[j-a for j in range(a+8,z-3) if b[j:j+4]==struct.pack('<I',ident)]
                offsets.update(P)
                C['idAt11Shifted']+=any(j in P for j in (7,9,13,15))
                rows.append([h,i,c,a,z,selector,ident,P])
    C['skipped']+=sum(map(len,K.values()))
    print(json.dumps(dict(counts=C,idOffsets=offsets.most_common(45),rows=rows),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
