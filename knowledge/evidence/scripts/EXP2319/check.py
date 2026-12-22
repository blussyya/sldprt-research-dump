from base64 import b64decode
from collections import Counter
import gzip
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import sys

S, native_src, feature_src, scope_src = map(Path, sys.argv[1:])
sys.path[:0] = [str(S / x) for x in ('EXP582', 'EXP301', 'EXP191')]
from linked_atom_graph import CLASS, rows, verify_graph
from component_property_rows import COMPONENT, CURVATURE
from manager import headers, manager

N = {r['h']:r for r in json.loads(native_src.read_text())}
F = {r['h']:r for r in json.loads(feature_src.read_text())['rows']}
Q = {r['h']:r for r in json.loads(scope_src.read_text())['rows']}
G = {r['file']:r for r in json.load(lzma.open(S/'EXP1110/original-rosters.json.xz'))['rows'] if r['file'] in N}
P = {(r[0],r[1]):r for r in json.load(gzip.open(S/'EXP301/ranges.json.gz')) if r[0] in N}

def dig(b):
    return sha256(b).hexdigest()

def u32(b, i):
    return struct.unpack_from('<I',b,i)[0]

out=[]
for line in sys.stdin:
    h,code,bs=json.loads(line)
    (i,b),(j,hd),(ci,cfg)=[(idx,b64decode(x)) for idx,x in bs]
    n=N[h]; f=F[h]; q=Q[h]; g=G[h]
    assert [x[3] for x in manager(b)]==[0]
    hh,_=headers(hd, code)
    assert [(x[3],x[4]) for x in hh]==[(1,0)]
    assert n['header']['metadata'][:2]==[dig(hd),dig(b)]
    assert [f['xml'], f['selected'], f['typedModels'], f['status']]==[0,0,[0],'agrees']
    assert all(q['sel'][k]==[0] for k in ('ids','active','matching','stamps'))
    a=b.index(CLASS)
    assert b.find(CLASS,a+1)==-1 and a==g['graph']+8 and i==g['stream']
    rr,_,end=rows(b,a)
    verify_graph(rr,Counter())
    ca,cz,ep=g['start'],g['end'],g['edgeCountAt']
    assert b[cz:a-8]==bytes(g['trailer']) and u32(b,ca)==len(rr)
    compact=[list(x) for x in struct.iter_unpack('<II',b[ca+4:ep-4])]
    assert compact==g['rows'] and u32(b,ep-4)==u32(b,ep)==0 and ep+4==cz
    atoms=[x[3]['atom'] for x in n['local']]
    assert [r[0] for r in rr]==[x[0] for x in compact]==atoms
    assert all(not any(r[2]) for r in rr)
    shift=[]
    for sh in (-4,-2,2,4):
        shift.append([sh,u32(b,ca+sh)==len(rr),b[a+sh:a+sh+len(CLASS)]==CLASS])
    assert not any(k or v for _,k,v in shift)
    p=cfg.index(COMPONENT); x=p+len(COMPONENT); z=cfg.index(CURVATURE,x)
    assert cfg.find(COMPONENT,p+1)==-1 and z-x==12 and cfg[x:z]==b'\x02'+bytes(11)
    assert P[h,ci]==[h,ci,code,p,x,z,0,[]]
    archive=[]
    for a0,a1,hash_,body,attrs in n['local']:
        atom=body['atom']; row=next(r for r in rr if r[0]==atom)
        mods=[v for _,name,_,v in attrs if name=='LAST_BODY_MODIFYING_FEATURE_ID']
        members=[v for _,name,_,v in attrs if name=='BODY_IN_LIGHTWEIGHT_PERM']
        assert mods==[body['modifier']]
        assert members==([] if body['member'] is None else [body['member']])
        assert body['ownerComplete'] and not body['worldMember'] and body['bodyCount']==1
        archive.append(dict(bounds=[a0,a1],digest=hash_,atom=atom,faces=body['faceCount'],
                            rawMember=members,featureListCounts=list(map(len,row[1])),
                            ownModifierHits=[x.count(mods[0]) for x in row[1]]))
    modifiers=[o['modifier'] for _,_,_,o,_ in n['local']]
    assert all(x['ownModifierHits']==[1,0] for x in archive)
    wrong_atom=sum(modifiers[1-k] in row[1][0] for k,row in enumerate(rr))
    foreign={o['modifier'] for key,r in N.items() if key!=h for _,_,_,o,_ in r['local']}
    wrong_file=sum(len(foreign.intersection(row[1][0])) for row in rr)
    assert wrong_atom==(2 if modifiers[0]==modifiers[1] else 0) and wrong_file==0
    out.append(dict(h=h,code=code,config=0,selectors=q['sel'],features=f,
        controls=dict(swappedAtomModifierHits=wrong_atom,otherFileModifierHits=wrong_file),
        cmgr=dict(slot=i,digest=dig(b),detailed=[a-8,end],compact=[ca,cz],shift=shift,words=[v for _,v in compact]),
        propertyList=dict(slot=ci,digest=dig(cfg),at=p,body=[x,z],rows=0),
        primary=n['primary'],historyStages=n['historyStages'],archive=archive))
assert len(out)==len(N)==2
print(json.dumps(sorted(out,key=lambda r:r['h']),sort_keys=True,separators=(',',':')))
