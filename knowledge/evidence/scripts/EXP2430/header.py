from pathlib import Path
from base64 import b64decode
from hashlib import sha256
from xml.etree import ElementTree as ET
from struct import unpack_from
import json,sys,zlib

S,P=map(Path,sys.argv[1:])
sys.path.insert(0,str(S/'EXP210'))
from header_logs import read,EPOCH
k,t=json.loads(P.read_bytes())
D=bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
def xml(b):
    if b.startswith(D):
        p=16;out=[]
        while p+8<=len(b):
            n,c=unpack_from('<II',b,p);p+=8
            if not n and not c:
                assert p==len(b);break
            assert n and c and p+c<=len(b)
            z=zlib.decompressobj();v=z.decompress(b[p:p+c]);p+=c
            assert z.eof and not z.unused_data and not z.unconsumed_tail and len(v)==n
            out.append(v)
        else:
            raise ValueError('missing wrapper terminator')
        b=b''.join(out)
    assert b'<!DOCTYPE' not in b.upper()
    return ET.fromstring(b if b.startswith(b'<') else b[1:])
logs=[]; keywords=set(); feature_xml=0; keywords_sources=0
for line in sys.stdin:
    r=json.loads(line); n=r['n'].split('/')[-1]; b=b64decode(r['raw'],validate=True)
    if n.lower().startswith('keywords'):
        keywords_sources+=1
        for x in xml(b).iter():
            valid=x.get('id','').isdigit() and x.get('Name')
            if valid:keywords.add((int(x.get('id')),x.get('Name')))
    elif n.lower().startswith('features'):
        for x in xml(b).iter():
            feature_xml+=x.get('swCreationTime','').isdigit() and int(x.get('swCreationTime'))==t
    else:
        _,end,items,spans=read(b,7000)
        ids=[a for a,z,label in spans if label=='logWord']
        assert len(ids)==len(items)
        cases=[]
        for i,(v,name,events) in zip(ids,items,strict=True):
            assert unpack_from('<I',b,i)[0]==v
            for at,what,_,_,clock,label in events:
                if label!='Created' or what!=0 or not EPOCH[0]<=clock<EPOCH[1]:
                    continue
                if not (v==k or clock==t):
                    continue
                assert unpack_from('<I',b,at+6)[0]==clock
                cases.append((v,name,clock,i,at+6))
        logs.append((r['i'],end,sha256(b).hexdigest(),cases))
assert len(logs)==1 and keywords_sources>=1
i,end,digest,cases=logs[0]
hit=[(ida,ta,(v,name) in keywords)for v,name,s,ida,ta in cases if (v,s)==(k,t)]
assert len(hit)==1
print(json.dumps(dict(slot=i,logEnd=end,streamSHA256=digest,featureExactCreated=len(hit),hits=hit,
                      featureIdOnly=sum(v==k and s!=t for v,_,s,*_ in cases),
                      secondOnly=sum(s==t and v!=k for v,_,s,*_ in cases),
                      keywordsSources=keywords_sources,featuresXMLSameTime=feature_xml),
                 sort_keys=True,separators=(',',':')))
