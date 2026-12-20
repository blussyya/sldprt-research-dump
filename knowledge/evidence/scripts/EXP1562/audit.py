"""Retain raw roles, null sentinel, and separate stored-word comparisons."""
from collections import Counter,defaultdict
import json
import lzma
import struct
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
r=P['rows']
assert len(r)==145 and P['face']==3548
states=defaultdict(Counter)
compare=defaultdict(lambda:defaultdict(Counter))
positiveVertexWords={}
binBelow=Counter()
for p in r:
    for k,w in p['tolerance'].items():
        for i,a in enumerate(w if isinstance(w,list) else [w]):
            states[k][a['state']]+=1
            if a['state']=='omitted':
                assert k=='vertex' and p['verts'][i] is None
                continue
            x=a['xt']
            assert x['section']==1 and x['byteOrder']=='be'
            n=struct.unpack('>d',bytes.fromhex(x['word']))[0]
            if a['state']=='null':
                assert x['word']=='c2bc928f996e0000'
            else:
                assert a['state']=='positive' and n>0
                assert n==struct.unpack('<d',bytes.fromhex(a['le']))[0]
                if k=='vertex':
                    key=p['verts'][i]
                    assert positiveVertexWords.setdefault(key,n)==n
    for q in p['measurements']:
        nm=q['question']
        for w,z in q['wordComparisons'].items():
            compare[nm][w][z]+=1
        if nm=='actual vertex to unbounded LINE':
            binBelow[p['binDisposition'],q['wordComparisons']['bodyResLinear']]+=1
assert len(positiveVertexWords)==3 and states['vertex']=={'positive':6,'null':280,'omitted':4}
assert all(states[k]=={'null':145} for k in ('edge','face','oppositeFace'))
assert states['body']=={'positive':145}
assert compare['actual vertex to unbounded LINE']['bodyResLinear']=={'below':205,'above':1}
assert all(z.get('above',0)==0 for q in compare.values() for w,z in q.items()if w=='vertex')
print(json.dumps({'states':states,'comparisons':compare,'positiveVertexMetres':positiveVertexWords,
                  'lineBinVsBody':[{ 'bin':k[0],'body':k[1],'count':v } for k,v in sorted(binBelow.items())]},
                 sort_keys=True,indent=1))
