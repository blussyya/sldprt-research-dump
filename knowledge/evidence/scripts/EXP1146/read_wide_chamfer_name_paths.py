"""Read counted chamfer lists in exact indexed feature scopes."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,1142)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from read_first_named_chamfer_group import MARK,ER


def main(root,maps,source):
    W=defaultdict(list)
    for r in json.loads(source.read_text())['rows']:
        W[r['file']].append(r)
    O=[];C=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h not in W:
            continue
        jobs=W.pop(h)
        Q=next(s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB'))
        names={(int(x.get('id')),x.get('Name'))for x in xml(Q)if x.get('id')and x.get('Name')}
        for r in jobs:
            s=next(q for q in f['streams']if q['id']==r['stream'])
            b=s['data'];a,z=r['at'][0],min(r['dimOffsets'])
            prior={j for u,_,j,k in candidates(b,features_tag(b))if u<a and (j,k)in names}
            S=[x.start()-22 for x in MARK.finditer(b,a,z)if x.start()-22>a+2]
            start=S[0]
            literal=b[start+2-len(ER):start+2]==ER
            if literal:start=start+2-len(ER)
            count=struct.unpack_from('<H',b,start-2)[0]
            assert count==r['sourceCount']
            N=[]
            refs=set()
            for i in range(count):
                p=S[i];v=min(p+156,S[i+1]if i+1<len(S)else z)
                tag=struct.unpack_from('<H',b,p)[0]
                if (i or not literal)and not 0x8000<=tag<0xffff:
                    C['uncheckedEdgeTag']+=1;continue
                F={}
                for w in range(p+40,v):
                    fmt,ctx,fr,doc,own,stamp,key=struct.unpack_from('<4H3I',b,w)
                    if ctx or not(0x8000<=fmt<0xffff and 0x8000<=fr<0xffff and 0<doc<20000):
                        continue
                    if own not in prior or not stamp or key>=200000:
                        continue
                    F[w]=([w,own,stamp,key],(fr,doc))
                P=[(p+40,)]if p+40 in F else []
                for _ in range(3):
                    P=[(*R,R[-1]+stride)for R in P for stride in (20,24,28)
                       if R[-1]+stride in F and F[R[-1]+stride][1]==F[R[0]][1]]
                if len(P)!=1:
                    C['openNameLayout']+=1;C['ambiguousNamePath']+=len(P)>1
                    continue
                R,=P
                refs.add(F[R[0]][1])
                N.append(dict(at=p,roleNames=[F[w][0]for w in R]))
            if N:
                C['readGroups']+=1;C['readNames']+=len(N);C['completeGroups']+=len(N)==count
                O.append({**r,'countAt':start-2,'count':count,'firstLiteral':literal,'rows':N,
                          'frAndDoc':sorted(refs),'moreSentinels':len(S)-count})
            if len(N)!=count:
                C['notRead']+=1
    assert not W
    print(json.dumps(dict(counts=C,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['owner']))),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
