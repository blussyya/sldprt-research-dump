"""Locate checked code-7000 flat and code-9000 reference plane fields."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked,merge,plan,read,write
sp=spec_from_file_location('previous_atlas',B/'EXP987'/'coverage.py')
A=module_from_spec(sp)
sp.loader.exec_module(A)
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

def class_bytes(n):
    v=n.encode()
    return struct.pack('<3H',65535,1,len(v))+v

output,root,maps,flat,planes=map(Path,sys.argv[1:])
requests=defaultdict(list)
for refs,name in ((flat,'flat'),(planes,'plane')):
    data=json.loads(refs.read_text())
    for r in data if name=='flat' else data['rows']:
        requests[r['file']].append((r,name))

wanted=defaultdict(set)
for f in inputs(root,maps):
    for r,kind in requests.pop(f['sha'],()):
        i=r['stream']
        b=f['streams'][i]['data']

        def mark(a,z,k):
            assert a<z<=len(b)
            wanted[f['sha'][:8],i,None].add((a,z,k,998,('outside',)))

        def named(a,s,k):
            v=class_bytes(s)
            assert b.startswith(v,a)
            mark(a,a+len(v),k)

        if kind=='flat':
            for a in (r['start'],r['alternate']):
                assert b[a]==1 and struct.unpack_from('<d',b,a+97)[0]==1
                mark(a,a+1,'legacyFlatPlacement.rotationFlag')
                mark(a+1,a+73,'legacyFlatPlacement.rotation')
                mark(a+73,a+97,'legacyFlatPlacement.translation')
                mark(a+97,a+105,'legacyFlatPlacement.scale')
            continue
        a=r['at']
        flag=r['rotation']
        p=72*flag
        named(a,'moConstraintCoincTwoLinesRefplaneData_c','twoLinePlane.class')
        mark(a+45,a+69,'twoLinePlane.origin')
        mark(a+69,a+93,'twoLinePlane.normal')
        assert b[a+93]==flag
        mark(a+93,a+94,'twoLinePlane.rotationFlag')
        if flag:
            mark(a+94,a+166,'twoLinePlane.rotation')
        mark(a+94+p,a+118+p,'twoLinePlane.translation')
        assert struct.unpack_from('<d',b,a+118+p)[0]==r['scale']==1
        mark(a+118+p,a+126+p,'twoLinePlane.scale')
        named(a+184+p,'moConstraintRefplaneInterfaceData_c','twoLinePlane.interfaceClass')
        named(a+225+p,'moRefPlaneCoincidentGeom_c','twoLinePlane.geomClass')
        if r['kind']=='temporary axis':
            named(a+257+p,'moTempAxisRef_w','twoLinePlane.temporaryAxisClass')
        if r['kind'] in ('named axes','line'):
            named(a+257+p,'moLineRef_w','twoLinePlane.lineClass')
        if r['kind']!='named axes':
            continue
        named(a+274,'moCompRefAxis_c','twoLinePlane.refAxisClass')
        assert len(r['refs'])==2 and all(q['pointCopied'] for q in r['refs'])
        for q in r['refs']:
            x=q['reference']
            assert struct.unpack_from('<II',b,x)==(q['axis'],q['stamp'])
            mark(x,x+4,'twoLinePlane.sourceAxisId')
            mark(x+4,x+8,'twoLinePlane.stampUnknown')
            assert b[x+34:x+42]==bytes.fromhex('c7cfffffc7cfffff')
            mark(x+34,x+42,'twoLinePlane.minus12345')
            y=q['pointAt']
            mark(y,y+24,'twoLinePlane.axisPoint')
            y=q['directionAt']
            mark(y,y+24,'twoLinePlane.axisDirection')
assert not requests

prior=json.loads((B/'EXP987'/'counts.json').read_text())
ledger={(d,i):r for d,i,r in read(186,'ledger')}
deltas=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None}for n in A.ATLAS_DELTAS]
adds=Counter()
conflicts=defaultdict(Counter)
update=[]
for h,(_,_,_,_,streams) in read(186,'atlas').items():
    for i,(kind,size,_) in enumerate(streams):
        key=(h[:8],i,None)
        if not (M:=wanted.pop(key,())):
            continue
        assert kind=='Config-N-ResolvedFeatures'
        cur=ledger[h[:8],i]
        for d in deltas:
            if p:=d.get(key):
                cur=merge(cur,p,size)
        clip=plan(cur,M,conflicts)
        if clip:
            update.append([*key,clip])
        for start,end,k,_,before in clip:
            assert before=='outside'
            adds[k]+=end-start
assert not wanted
n=sum(adds.values())
remain=dict(prior['remainingBytes'])
remain['extracted']-=n
other=('remainingDownstreamIdData','remainingCAMStream','remainingCMgr','remainingDisplayLists',
       'remainingExpanded','remainingVisualStates','expandedExplicitUnknown')
print(json.dumps(dict(deltaSHA256=write(output,sorted(update)),byLabel=adds,conflicts=conflicts,
                      newExtractedBytes=n,remainingBytes=remain,
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      extractedExplicitUnknown=prior['extractedExplicitUnknown']+sum(v for k,v in adds.items() if A.labelled_unknown(k)),
                      **{k:prior[k] for k in other}),sort_keys=True,indent=2))
