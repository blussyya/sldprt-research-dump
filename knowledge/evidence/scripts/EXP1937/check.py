from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]);mode=sys.argv[2]
prior=json.load(lzma.open(p/'EXP1763'/('original-proof.json.xz' if mode=='original' else 'net-proof.json.xz')))
baseline={(x['h'],x['stream'],x['frame']):x for x in prior}
old={(x['h'],x['stream'],x['frame']):x for x in json.load(lzma.open(p/'EXP1712/proof.json.xz'))['frames']}
assert len(baseline)==len(prior)
events=('rotate','scale','translate','reflect','split','merge','transfer','change')
PK=((0,0,0,0,3,5,0,0),(0,1,0,0,1,1,1,1),(1,1,1,1,1,1,1,1),(2,2,2,2,3,5,0,0),
    (2,2,2,2,1,1,1,1),(0,0,0,0,3,6,0,0),(2,2,2,2,3,6,0,0))
C=Counter(); codes=[Counter() for _ in events]; byVersion=defaultdict(Counter); cohorts=defaultdict(set)
pattern=Counter(); examples={}; ranges=[]
for f in json.load(sys.stdin):
    key=(f['h'],f['stream'],f['frame'])
    raw=f.pop('actionAudit');assert f==baseline.pop(key) and f['counts']['defs']==len(raw)
    fr=[]; derived=[]
    for node,a,z,b,e,v,shifts in raw:
        v=tuple(v);assert z-a==8 and len(v)==8 and e-b in (14,16,17)
        for i,x in enumerate(v):codes[i][x]+=1
        C['records']+=1;byVersion[str(f['code'])]['defs']+=1
        byVersion[str(f['code'])]['owner-width '+str(e-b)]+=1
        for q,x,y in shifts:
            C['shift trials']+=1;C['shifted equal tuple']+=x;C['shifted fully bound equal tuple']+=y
        label=PK.index(v)+1 if v in PK else None
        rev=v[4:]+v[:4]
        swapped=PK.index(rev)+1 if rev in PK else None
        if label:byVersion[str(f['code'])]['documented vector matches']+=1;C['physical order class '+str(label)]+=1
        else:C['other action vector']+=1
        if swapped:C['rotated order class '+str(swapped)]+=1
        if label and swapped:C['both physical and rotated order class']+=1
        if any(x>6 for x in v):
            C['undefined action code records']+=1
            for j,x in enumerate(v):
                if x>6:byVersion[str(f['code'])]['undefined pos '+str(j)+' code '+str(x)]+=1
        pattern[v]+=1
        examples.setdefault(v,[*key,f['code'],node,a])
        cohorts[v].add(f['h'])
        fr.append([node,a,z])
        derived.extend([[a,z,'localAttributeDef.actions.declaredCodeOctets'],[b,e,'localAttributeDef.legal_owners.literalBoolOctets']])
    if mode=='original':
        t=old.pop(key);assert t['streamDigest']==f['streamDigest'] and t['expandedDigest']==f['expandedDigest']
        derived.sort()
        packed=json.dumps([*key,derived],separators=(',',':'))
        assert sha256(packed.encode()).hexdigest()==t['assignmentDigest']
        assert sum(z-a for a,z,_ in derived)==t['take'] and len(derived)==t['spans']
    ranges.append([*key,f['code'],f['expandedDigest'],fr])
assert not baseline and (mode=='net' or not old)
assert C['records']==(3583 if mode=='original' else 10777)
print(json.dumps({'summary':C,'physicalEvents':events,'observedPerSlot':codes,'versions':byVersion,
    'vectors':[[v,k,len(cohorts[v]),examples[v]]for v,k in sorted(pattern.items())],
    **({'originalRanges':ranges}if mode=='original' else {})},sort_keys=True,separators=(',',':')))
