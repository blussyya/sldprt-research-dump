"""Read an owner's D1 without selecting from the later native geometry."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S / f'EXP{n}') for n in (183, 195, 203, 330, 458)]
from arrays import inputs
from external_document_spans import declaration
from feature_nodes import candidates, features_tag
from named_scalars import generic
from parameters import keyword, NUMBER

D = declaration('ThreeDRadiusDim_c')
FILLET = declaration('Fillet_c')
CHAMFER = declaration('Chamfer_c')


def main(root, maps, scope):
    W = defaultdict(list)
    for q in json.loads(scope.read_text()):
        W[q["file"]].append(q)
    O = []
    C = Counter()
    for f in inputs(root, maps):
        if not (jobs := W.pop(f['sha'], [])):
            continue
        K,labels=keyword(next(s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')))
        for i in set(q['stream'] for q in jobs):
            s=next(s for s in f['streams'] if s['id']==i)
            b=s['data']
            try:
                t=features_tag(b)
                F=[(a,z,j,n)for a,z,j,n in candidates(b,t)if (j,n) in K]
            except (AssertionError,TypeError,struct.error,IndexError):
                C['featureIndexUnavailable']+=sum(q['stream']==i for q in jobs)
                continue
            BY=defaultdict(list)
            for (a,_,j,n),(z,*_) in zip(F,[*F[1:],(len(b),)]):
                BY[j].append((a,z,n))
            tx={a+len(D)+6 for m in re.finditer(re.escape(D),b)if (a:=m.start())>=0
                and a+len(D)+6<len(b)and struct.unpack_from('<I',b,a+len(D))[0] in (1,2,3)}
            params=list(generic(b,t,f['version']))
            for q in (q for q in jobs if q['stream']==i):
                C['groups']+=1
                sel=BY.get(q['owner'],[])
                if len(sel)!=1:
                    C['featureAnchors:nonUnique']+=1
                    continue
                (a,z,n),=sel
                short=[]
                kind='literalFillet'if b[a-len(FILLET):a]==FILLET else ('literalChamfer'if b[a-len(CHAMFER):a]==CHAMFER else 'shortOrOther')
                for p,ne,v,d,_ in params:
                    if not a<p<z or d!='D1':continue
                    r=struct.unpack_from('<d',b,v)[0]
                    if not 1e-8<=r<=10:continue
                    word=labels.get(d+'@'+n,[])
                    isRadius=any(NUMBER.fullmatch(s)[1]=='R' for s in word)
                    h=p in tx
                    short.append(dict(at=v,radius=r,literalTyped=h,radialKeyword=isRadius))
                C[kind]+=1
                C['radialTypedCandidates:'+str(sum(x['literalTyped']for x in short))]+=1
                C['radialKeywordCandidates:'+str(sum(x['radialKeyword']for x in short))]+=1
                C['allD1:'+str(len(short))]+=1
                R={x['radius']for x in short if x['literalTyped'] or x['radialKeyword']}
                if len(R)==1:
                    C['selected']+=1
                    O.append(dict(file=f['sha'],stream=i,parent=q['parent'],owner=q['owner'],code=f['version'],
                                  kind=kind,value=next(iter(R)),candidates=short))
    assert not W
    print(json.dumps(dict(counts=C,rows=O),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
