"""Check the same preceding-name distance in independent typed Net streams."""
import base64
from collections import Counter
import json
import lzma
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
load=lambda p:json.loads(lzma.decompress((S/p).read_bytes()))
known={(x['file'],x['stream']):x for x in load('EXP898/checked-heldout-layout.json.xz')
       if len(x['tags'])==1 and x['possible'] and 'literal' in x}
names={}
for h,i,a,typ,n,words,_ in load('EXP1160/net-copied-native-words.json.xz'):
    if typ==83 and n==3:names.setdefault((h,i),[]).append([a,words])
src=Path(__file__).with_name('line_prefix.py').read_text()
body=src[src.index('H=struct.Struct'):src.index('R=[];C=Counter()')]
import math
exec(body)
C=Counter();rows=[]
for line in sys.stdin:
    h,i,c,raw=json.loads(line)
    C['literalLineStreams']+=1
    if (h,i) not in known:continue
    C['independentClassWitnessStreams']+=1
    b=base64.b64decode(raw);x=known[h,i]
    t,=x['tags'];p=x['pointTag']
    literal=x['literal']['at']
    text=b'moLineBackedUpData_c'
    assert b[literal:literal+6+len(text)]==struct.pack('<3H',65535,1,len(text))+text
    prior=[q['at'] for q in x['possible'] if points(b,q['at'],t,p)]
    C['streamsWithCompleteShortWitness']+=bool(prior)
    for a,words in names.get((h[:8],i),()):
        assert list(struct.unpack_from('<3i',b,a))==words
        cnd=a+12+140
        if not any(x<cnd for x in prior):continue
        C['checkedNameAnchorsAfterWitness']+=1
        if points(b,cnd,t,p):
            C['sameDistancePrefix']+=1
            rows.append([h,i,c,a,cnd,[cnd+4,cnd+30]])
        C['shiftedPrefix']+=sum(bool(points(b,cnd+d,t,p)) for d in (-4,-2,2,4))
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
