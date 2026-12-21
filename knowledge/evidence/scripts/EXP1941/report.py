from collections import Counter
import json,sys
candidates,proof=map(lambda p:json.load(open(p)),sys.argv[1:])
A={tuple(x[:2]):x for x in candidates['anchors']}
C=Counter();D=Counter()
for x in proof:
    n=x['native'];d=-2 if x['expected']==40 else 3;other=3 if d==-2 else -2
    tags={tuple(k[:2])for a in n['main']for k in a[2]}
    if tags!={('face',x['expected'])}:
        C['wrongOrMissingType']+=1
        continue
    if any(n['shifts']):
        C['shiftedNativeSuffix']+=1
        continue
    C['accepted']+=1;C['withSiblingMatch']+=any(y[1]['main']for y in x['siblings'])
    D[x['expected']]+=1
    key=x['h'],x['i'];fr,doc=x['anchor'][2:4];t=x['localClass']
    assert A[key][5:7]==[fr,doc] and t==fr+d and x['a']!=x['anchor'][1]
    for k,y in A.items():
        wrongFr,wrongDoc=y[5:7]
        if k==key or (wrongFr,wrongDoc)==(fr,doc):continue
        C['differentForeignScopeTrials']+=1
        C['foreignSameRoleWord']+=wrongFr+d==t
        C['foreignWrongRoleWord']+=wrongFr+other==t
        C['foreignFullWrongRole']+=(wrongFr+other,wrongFr,wrongDoc)==(t,fr,doc)
print(json.dumps(dict(counts=C,acceptedByType=D,scopes=len(A),
                      candidateCount=len(proof),scopeLeadCounts=candidates['counts']),sort_keys=True))
