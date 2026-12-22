from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import sys

S,native_src,scope_src=map(Path,sys.argv[1:])
sys.path[:0]=[str(S/x) for x in ('EXP582','EXP191')]
from linked_atom_graph import CLASS,rows,verify_graph
from manager import manager,headers

N={r['h']:r for r in json.loads(native_src.read_text())['rows']}
Q={r['h']:r for r in json.loads(scope_src.read_text())['rows']}
old={r['h']:r for r in json.load(lzma.open(S/'EXP2048/census.json.xz'))['rows'] if r['h'] in N}
G={}
for r in json.load(lzma.open(S/'EXP1110/original-rosters.json.xz'))['rows']:
    if r['file'] in N:
        G.setdefault(r['file'],[]).append(r)

def digest(b):
    return sha256(b).hexdigest()

counts={}
out=[]
for line in sys.stdin:
    h,code,config_ids,bs=json.loads(line)
    (i,b),(_,hdr),(ci,cfg)=[(idx,b64decode(x) if x is not None else None) for idx,x in bs]
    n=N[h]; q=Q[h]; o=old[h]; sel=q['sel']
    assert n['cfg']==o['cfg']==sel['selected']==0
    for key in ('cfgProof','sources','states','localDigest','primaryDigest'):
        assert n[key]==o[key]
    assert n['cfgProof']['metadata'][:2]==[digest(hdr) if hdr else None,digest(b)]
    assert all(x['scope']['world']['root']==0 and not x['scope']['bodies'] for x in n['sources'])
    assert all(y['guarded'] and not any(z['scope']['bodies'] for z in y['steps']) for y in n['states'])
    mgr=manager(b)
    hs,_=headers(hdr,code) if hdr else ([],None)
    scoped=(0 in config_ids and bool(cfg) and bool(hs) and {(x[3],x[4]) for x in mgr}=={(x[4],x[6]) for x in hs})
    own=[]; siblings=[]
    for g in G[h]:
        at=g['graph']; assert i==g['stream'] and b[at+8:at+8+len(CLASS)]==CLASS
        rr,fields,end=rows(b,at+8)
        verify_graph(rr,Counter())
        assert len(rr)==g['knownKeys']
        indexes=[x for x,z in enumerate(mgr) if z[2]<=at]
        assert indexes
        ix=max(indexes); owner=mgr[ix][3]
        assert ix+1==len(mgr) or end<=mgr[ix+1][0]
        assert not any(b[at+8+d:at+8+d+len(CLASS)]==CLASS for d in (-4,-2,2,4))
        atom={k:[list(f) for f in fs] for k,fs,*_ in rr}
        compact=None
        if g.get('rows'):
            a,z,p=g['start'],g['end'],g['edgeCountAt']
            assert p+4+8*len(g['links'])==z and b[z:at]==bytes(g['trailer'])
            compact=[list(v) for v in struct.iter_unpack('<II',b[a+4:p-4])]
            assert compact==g['rows'] and len(compact)==struct.unpack_from('<I',b,a)[0]
        info=dict(config=owner,range=[at,end],atoms=atom,compact=compact)
        (own if owner==0 else siblings).append(info)
    archive=[]
    for raw, prior in zip(n['local'],o['local'],strict=True):
        vals=raw.pop('rawAttributes')
        assert raw==prior and not raw['refusal'] and raw['scope']['world'] is None
        body,=raw['scope']['bodies']
        assert body['ownerComplete']
        atom,mod,mem=(body[k] for k in ('atom','modifier','member'))
        for key,expected in [('ATOM_ID_2001',atom),('LAST_BODY_MODIFYING_FEATURE_ID',mod),('BODY_IN_LIGHTWEIGHT_PERM',mem)]:
            assert [v for nid,k,_,v in vals if k==key and nid==body['id']]==([] if expected is None else [expected])
        a=dict(atom=atom,modifier=mod,member=mem,frame=[raw['at'],raw['end'],raw['digest']],kind=body['kind'])
        A=[g['atoms'][atom] for g in own if atom in g['atoms']]
        a['ownLists']=A
        a['siblingLists']=[g['atoms'][atom] for g in siblings if atom in g['atoms']]
        a['wrongOwnAtomHits']=sum(other!=atom and features[0]==[mod] for g in own for other,features in g['atoms'].items() if mod is not None)
        a['verdict']='noCheckedConfigMetadata' if not scoped else 'noOwnAtom' if not A else 'ambiguousOwnAtom' if len(A)!=1 else 'nonSingleton' if len(A[0][0])!=1 else 'match' if A[0][0][0]==mod else 'modifierMismatch'
        group='absent' if mem is None else str(mem)
        counts.setdefault(group,Counter())[a['verdict']]+=1
        archive.append(a)
    out.append(dict(h=h,code=code,cfg=0,configSlot=ci,configDigest=digest(cfg) if cfg else None,managerSlot=i,managerDigest=digest(b),
                    selectors=n['cfgProof'],ordinaryConfigIds=config_ids,localDigest=n['localDigest'],
                    historyStages=sum(len(x['steps']) for x in n['states']),ownGraph=own,siblingGraph=siblings,archive=archive))
assert len(out)==28 and sum(len(x['archive']) for x in out)==149
for a in out:
    for b0 in a['archive']:
        mod=b0['modifier']
        b0['wrongFileSameAtomHits']=sum(
            g['atoms'].get(b0['atom'],[[]])[0]==[mod]
            for other in out if other['h']!=a['h'] and other['code']==a['code']
            for g in other['ownGraph'] if mod is not None)
print(json.dumps(dict(rows=sorted(out,key=lambda r:r['h']),counts=counts),sort_keys=True,separators=(',',':')))
