from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack_from,error
import json
import lzma
import re
import sys

S,C=map(Path,sys.argv[1:])
sys.path[:0]=[str(S/f'EXP{e}') for e in (582,191)]
from linked_atom_graph import CLASS,rows,verify_graph
from manager import headers,manager

A={x['h']:x for x in json.loads(C.read_bytes())['rows']}
assert len(A)==36
G=defaultdict(list)
for name in ('original','net'):
    for g in json.load(lzma.open(S/'EXP1110'/(name+'-rosters.json.xz')))['rows']:
        G[g['file']].append(g)
U=lambda b,a:unpack_from('<I',b,a)[0]
D=lambda b:sha256(b).hexdigest()
out=[]
for h,raw in map(json.loads,sys.stdin):
    n=A.pop(h)
    assert all(not s['scope']['bodies'] and s['scope']['faceCount']==0 for s in n['sources'])
    assert all(not p['scope']['bodies'] and p['scope']['faceCount']==0 for z in n['states'] for p in z['steps'])
    q={name:(i,b64decode(b,validate=True)) for i,name,b in raw}
    rr=dict(h=h,g=n['group'],c=n['code'],cfg=n['cfg'],selector=n['sel'],primary=n['primaryDigest'],
            historyStages=sum(len(s['steps']) for s in n['states']),metadataProof=n['cfgProof'],
            numberOfLocalFrames=len(n['local']),graphStatus='no readable numeric scope',graphs=[])
    out.append(rr)
    if not n['local'] or not all(k in q for k in ('cmgr','cmgrhdr2')):
        continue
    ci,c=q['cmgr']; hi,hd=q['cmgrhdr2']
    try:
        mm=manager(c)
        hdr,_=headers(hd,n['code'])
    except (AssertionError, UnicodeError, IndexError, error):
        continue
    assert D(hd)==n['cfgProof']['metadata'][0] and D(c)==n['cfgProof']['metadata'][1]
    keys=sorted((z[3],z[4]) for z in mm)
    if keys!=sorted((z[4],z[6]) for z in hdr) or any(x[0]>=y[0] for x,y in zip(mm,mm[1:])):
        continue
    known={r[3]:i for i,r in enumerate(mm)}
    if n['cfg'] not in known or len(known)!=len(mm):
        continue
    idx=known[n['cfg']]
    a=mm[idx][2]; z=mm[idx+1][0] if idx+1<len(mm) else len(c)
    rr['graphStatus']='no complete scoped linked graph'
    outside=[]
    for hit in re.finditer(re.escape(CLASS),c):
        p=hit.start()
        if p-8<a or p>=z:
            outside.append(p)
            continue
        try:
            table,_,end=rows(c,p)
            verify_graph(table,Counter())
        except (AssertionError, IndexError, ValueError, error):
            continue
        if end>z:
            continue
        byAtom={x[0]:(x[1],x[2]) for x in table}
        pids=list(byAtom)
        checks=[]
        recalls=[g for g in G[h] if g['stream']==ci and g['graph']==p-8]
        comparison=None
        if len(recalls)==1:
            r=recalls[0]
            first=r['start']; end0=r['end']; e=r['edgeCountAt']
            assert 0<=first<e<end0<=p-8 and c[end0:p-8]==bytes(r['trailer'])
            assert U(c,first)==len(r['rows'])
            parsed=[list(unpack_from('<2I',c,i)) for i in range(first+4,e-4,8)]
            assert parsed==r['rows']
            comparison=dict(knownFirst=first,knownEnd=end0,compactCount=len(parsed),compactEntries=[])
            compact=dict(parsed)
        else:
            compact={}
        archive_ids=set()
        for f in n['local']:
            assert f['scope']['faceCount']>0
            body,=f['scope']['bodies']
            atom=body['atom']; modifier=body['modifier']
            archive_ids.add(atom)
            tab=byAtom.get(atom)
            status=dict(frame=[f['at'],f['end']],digest=f['digest'],faceCount=body['faceCount'],
                        bodyKind=body['kind'],membership='absent' if body['member'] is None else str(body['member']),
                        exactAtom=tab is not None,ownModifier=0,otherAtomModifier=0,compactWordClass=None)
            if tab and modifier is not None:
                status['ownModifier']=sum(bool(modifier in t) for t in tab[0])
                status['otherAtomModifier']=sum(any(modifier in t for t in x[0]) for b,x in byAtom.items() if b!=atom)
            if atom in compact:
                status['compactWordClass']='zero' if compact[atom]==0 else 'one' if compact[atom]==1 else 'other'
                comparison['compactEntries'].append([f['at'],status['compactWordClass'],status['membership']])
            checks.append(status)
        controls=[sum(U(c,p-8+j)==len(pids) for j in (-4,-2,2,4)),
                  sum(c[p+j:p+j+len(CLASS)]==CLASS for j in (-4,-2,2,4))]
        rr['graphs'].append(dict(bounds=[p-8,end],scope=[a,z],stream=ci,digest=D(c),
                                 archiveUse=checks,linkedCount=len(pids),unmatchedLinkedAtoms=len(set(pids)-archive_ids),
                                 shiftedReads=controls,compact=comparison))
    rr['otherScopeClassDeclarations']=len(outside)
    if len(rr['graphs'])==1:
        rr['graphStatus']='one complete scoped linked graph'
    elif rr['graphs']:
        rr['graphStatus']='multiple complete scoped linked graphs'
assert not A
print(json.dumps(sorted(out,key=lambda x:x['h']),sort_keys=True,separators=(',',':')))
