import json
import lzma
import sys
from collections import Counter

A,B=(json.load(lzma.open(p)) for p in sys.argv[1:])
for a,b in zip(A,B,strict=True):
    for k in ('h','code','config','stream','frame','streamDigest','expandedDigest'):
        assert a[k]==b[k]
    r=Counter()
    shell=Counter()
    for x,z,name,v,label,idx,scope,_ in a['accepted']:
        if name=='REGION.type':r[scope[1],v]+=1
        if name=='SHELL.edge':
            shell[scope[1]]+=1
            assert scope[-2]==next(x['edges'] for x in b['rows'] if x['body']==scope[1])
    for q in b['rows']:
        assert shell[q['body']]==q['shells']
        assert Counter(q['regionTypes'])==Counter({v:n for (i,v),n in r.items() if i==q['body']})
print(len(A))
