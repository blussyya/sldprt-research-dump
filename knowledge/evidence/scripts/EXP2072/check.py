"""Check the two zero double-width slots against independently typed thickness."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, math, re, struct, sys
from xml.etree import ElementTree as ET

S,D=map(Path,sys.argv[1:])
sys.path.insert(0,str(S/'EXP458'))
from named_scalars import generic,features_tag,candidates

target={r['h']:r for r in json.loads((D/'thin.json').read_bytes())['rows']}
control={r['archive']['file']:r['archive']for r in json.loads((S/'EXP875/checked-thickness.json').read_bytes())}
NAME=bytes.fromhex('fffeff09')+'Thickness'.encode('utf-16le')
LEAD=bytes.fromhex('0000000000000040ffffffff01000000fffeff000000')
ZERO=bytes(8)
C=Counter()
out=[]

def typed_config(v):
    for m in re.finditer(re.escape(NAME),v):
        p=m.end()
        if not v.startswith(LEAD,p):continue
        a=p+len(LEAD)
        if a+8>len(v):continue
        x=struct.unpack_from('<d',v,a)[0]
        if math.isfinite(x):yield a,v[a:a+8],x

for ln in sys.stdin:
    r=json.loads(ln)
    h=r['h']
    B=b64decode(r.pop('rf'))
    raw=r.pop('config')
    A=b64decode(raw) if raw is not None else b''
    kw=r.pop('keywords')
    r['keywordsRead']=bool(kw)
    dims={}
    if kw:
        K=b64decode(kw)
        assert b'<!DOCTYPE' not in K and b'<!ENTITY' not in K
        doc=ET.fromstring(K if K.startswith(b'<') else K[1:])
        assert doc.tag=='Keywords'
        for e in doc.iter():
            if e.get('Name') and (e.get('id')or'').isdigit():
                dims[int(e.get('id')),e.get('Name')]=list(e.findall('Dimension'))
    r['documentThicknessKeywordLabels']=sum((d.get('Name') or '').casefold()=='thickness' for dd in dims.values() for d in dd)

    r['ordinaryConfigDigest']=sha256(A).hexdigest() if raw is not None else None
    v=list(typed_config(A))
    r['configTypedThickness']=len(v)
    r['configPositiveThickness']=sum(x>0 for _,_,x in v)
    if h in control:
        c=control[h]
        own=[(a,b)for a,b,x in v if a==c['thicknessAt'] and x==c['thickness'] and x>0]
        assert len(own)==1
        z,b=own[0]; off=c['exactCopy']
        assert B[off:off+8]==b
        assert not any(B[off+d:off+d+8]==b for d in (-4,-2,2,4))
        r['control']=dict(configOffset=z,rfOffset=off,exactPositiveBits=True)
        features=[(fid,n) for off,_,fid,n in candidates(B,features_tag(B)) if fid==c['templateOwner'] and off==c['template']]
        assert len(features)==1
        r['control']['independentKeywordThicknessLabel']=any((x.get('Name') or '').casefold()=='thickness' for x in dims.get(features[0],[]))
        C['positiveSameConfigControls']+=1
        out.append(r)
        continue
    q=target[h]
    a=q['q']
    assert B[q['p']:a]==bytes.fromhex('ffff01000c00')+b'moThinSpec_c' and B[a+2:a+18]==bytes(16)
    assert sha256(B).hexdigest()==q['rfDigest']
    C['targetBodies']+=1
    tag=features_tag(B)
    startTag=struct.unpack_from('<H',B,a)[0]
    C['namedNodeTagMatches']+=tag==startTag
    eligible=[(off,fid,n) for off,_,fid,n in candidates(B,tag) if (fid,n) in dims]
    r['keywordLinkedRFFeatures']=len(eligible)
    r['keywordLinkedRFFeaturesWithThicknessLabel']=sum(any((d.get('Name') or '').casefold()=='thickness' for d in dims[fid,n]) for _,fid,n in eligible)
    nodes=list(generic(B,tag,q['c']))
    settings=[(off,B[off:off+8],k)for _,_,off,n,k in nodes if n.casefold()=='thickness']
    other=[(off,B[off:off+8])for _,_,off,n,k in nodes if n=='D1']
    r['rfNamedThickness']=len(settings)
    r['rfPositiveD1']=sum(math.isfinite(x) and x>0 for _,b in other for x in [struct.unpack('<d',b)[0]])
    r['rfZeroD1OffRoleControls']=sum(b==ZERO for _,b in other)
    r['shortWordEqualsRFNamedNodeTag']=tag==startTag
    r['payloadOffset']=a
    r['twoZeroDoubleWidthSlots']=[a+2,a+10]
    C['typedPositiveSettingsMatchingZeroSlots']+=sum(x>0 and b==ZERO for _,b,x in v)
    C['namedZeroThicknessRF']+=sum(b==ZERO for _,b,_ in settings)
    C['unownedZeroD1Comparisons']+=r['rfZeroD1OffRoleControls']
    C['unownedPositiveD1Comparisons']+=r['rfPositiveD1']
    out.append(r)
assert len(out)==len(target)+len(control)
print(json.dumps(dict(counts=dict(C),rows=sorted(out,key=lambda r:r['h'])),sort_keys=True,separators=(',',':')))
