from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
from base64 import b64decode
from struct import unpack_from
import json
import re
import sys
import zlib

S=Path(sys.argv[1]); mode=sys.argv[2]
root=S/'EXP1682/proof.json'
V={q['h']:q for q in json.loads(root.read_bytes())['streams']}
if mode=='scope':
    out=[dict(h=r['h'],i=r['i'],j=r['j'],c=r['c'],total=r['end'][1],size=r['expanded'],
              info=[0,r['end'][1],'wrapper',[[16,r['end'][0],0,r['expanded']]],r['expanded']]) for r in V.values()]
    print(json.dumps(out,separators=(',',':'),sort_keys=True))
    sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (567,268,266)]
from standalone_topology_prefixes import fields,prefix
from topology_naming_rows import naming
from short_reference_prefixes import KEY
D=lambda b:sha256(b).hexdigest()
L=bytes.fromhex('ffff01001400')+b'moEndFaceSurfIdRep_c'
added=defaultdict(list)
for n in (1682,2110):
    ext='delta.json.xz' if n==1682 else 'delta.json'
    obj=(S/f'EXP{n}'/ext).read_bytes()
    if n==1682:
        import lzma
        obj=lzma.decompress(obj)
    for h,i,j,r in json.loads(obj):
        for a,z,*_ in r:added[h[:8],i,j].append((a,z))
out=[]; probe=[]; C=Counter()
for line in sys.stdin:
    q=json.loads(line); h=q['h']; r=V.pop(h)
    data=b64decode(q['data'],validate=True)
    saved=b64decode(q['stream'],validate=True)
    p,z=q['comp']
    CHECK=zlib.decompressobj()
    assert CHECK.decompress(saved[p:z],r['expanded']+1)==data
    assert CHECK.eof and not CHECK.unconsumed_tail and not CHECK.unused_data
    assert saved[z:]==bytes(8) and D(saved)==r['streamHash'] and D(data)==r['expandedHash']
    assert q['comp']==r['compressed'] and q['i']==r['i'] and q['j']==r['j'] and q['c']==r['c']
    for a,z,left,right,digest in r['gaps']:
        assert D(data[a:z])==digest
        C['gaps']+=1
        for start in range(a,z-15):
            q0=naming(data,start)
            if q0 and q0[1] and 0<q0[2]<65536 and 700000000<=q0[3]<=2200000000:
                a0,z0=start+8,start+16
                assert not any(a0<q1 and q0<a0+8 for q0,q1 in added[h[:8],r['i'],r['j']])
                assert all(data[a0+j:z0+j]!=data[a0:z0] for j in (-4,-2,2,4))
                probe.append((h,r['i'],r['j'],a0,z0,[q0[2],q0[3]],r['expandedHash']))
        for m in re.finditer(re.escape(KEY),data[a:z]):
            p=a+m.start()-20
            seq=prefix(data,p)
            if not seq:
                continue
            assert a<=p-2 and p+38==z and right=='expandedVisual.surfaceNameDeclaration'
            assert data[z:z+len(L)]==L
            assert all(not prefix(data,p+j) for j in (-4,-2,2,4))
            assert all(data[z+j:z+j+len(L)]!=L for j in (-4,-2,2,4))
            assert not any(p-2<q1 and q0<p+38 for q0,q1 in added[h[:8],r['i'],r['j']])
            out.append(dict(h=h,i=r['i'],j=r['j'],c=r['c'],a=p-2,z=z,expanded=r['expandedHash'],
                            boundaryLabel=right,variant=seq[2],dataSHA256=D(data[p-2:p+38]),
                            framingFields=fields(p,False)))
assert not V and len(out)==len(probe)==1 and C['gaps']==11
if mode=='candidate':
    print(json.dumps(probe[0][5],separators=(',',':')))
    sys.exit()
assert mode=='proof'
native=json.loads(Path(sys.argv[3]).read_bytes())
prior=json.loads((S/'EXP2110/proof.json').read_bytes())['checkedWitnesses']
assert len(native)==len(prior)==2
nt=[]
for a,b in zip(native,prior,strict=True):
    assert all(a[k]==b[k] for k in ('h','cfg','base','history','main','forks'))
    nt.append(dict(cfg=a['cfg'],nativeFrame=a['base'],history=a['history'],stages=len(a['names']),
                   featureWordMatches=sum(r['featureOnlyOrPair'] for r in a['names']),
                   secondWordMatches=sum(r['secondOnlyOrPair'] for r in a['names']),
                   wholeKeyMatches=sum(len(r['both']) for r in a['names'])))
assert not any(x['wholeKeyMatches'] for x in nt)
header=json.loads(Path(sys.argv[4]).read_bytes())
assert header['featureExactCreated']==1 and header['hits'][0][2] and header['keywordsSources']==1
h,i,j,a,z,_,expanded=probe[0]
pair=dict(h=h,i=i,j=j,a=a,z=z,expanded=expanded,header=header,
          field='expandedVisual.archivedFeatureCreatedPairLE32')
out0=out[0]; fsum=sum(y-x for x,y,_ in out0['framingFields'])
assert fsum==out0['z']-out0['a']==40
print(json.dumps(dict(original=out,unknownNamingCandidateNativeControl=nt,priorGaps=C['gaps'],
                      proposedLabel='expandedVisual.topologyReference.checkedFraming',
                      baseOutside=671,mapped=fsum+z-a,remainder=671-fsum-(z-a),createdPair=pair),
                 sort_keys=True,separators=(',',':')))
