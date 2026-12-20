"""Join the exact whole-solid proofs by file hash and selected config."""
from collections import Counter
from pathlib import Path
import json,lzma,sys

O=Path(sys.argv[1])
def read(name):
    p=O/name
    return json.loads(lzma.decompress(p.read_bytes())) if p.suffix=='.xz' else json.loads(p.read_text())
base=read('membership.json')['rows']
refs={(r['h'],r['sel']['selected']):r for r in base if r.get('native')and r['native'].get('faces')}
items={}
def choose(rows,pick,name,count):
    L=[r for r in rows if pick(r)]
    assert len(L)==count
    for r in L:
        key=(r['h'],r['config'])
        src=refs.pop(key)
        assert r['group']==src['group'] and r['code']==src['code']
        assert src['native']['bodies']==1 and src['native']['errors']==0
        family,face_count,focus=name(r)
        assert face_count==src['native']['faces'] and key not in items
        items[key]=dict(file=r['h'],config=r['config'],version=r['code'],cohort=r['group'],family=family,faces=face_count,controls=focus)
    return set((r['h'],r['config'])for r in L)
convex={(r['h'],r['config'])for r in read('convex.xz')if r['status']=='exact whole selected convex hull'}
assert len(convex)==24
T=choose(read('prism.xz'),lambda r:r['status']=='exact whole linear prism',
         lambda r:(('convex line-and-plane' if (r['h'],r['config'])in convex else 'other linear prism'),
                   r['certificates'][0]['faces'],dict(profilePairs=len(r['certificates']))),29)
assert convex<=T
plain={(r['h'],r['config']):r['candidate'] for r in read('cylinder.xz')if r.get('status','').startswith('exact whole')}
assert len(plain)==37
stepped={(r['h'],r['config'])for r in read('cone.xz')if (r.get('meridian')or {}).get('status')=='exact stepped meridian'}
assert len(stepped)==1
def coax(r):
    key=r['h'],r['config']
    k=plain.get(key)
    if not k:k=('stepped coaxial with cone' if key in stepped else 'stepped coaxial cylinders')
    return k,r['faces'],dict(coaxialFaceTypes=r['wallTypes'])
Z=choose(read('coax.xz'),lambda r:(r.get('meridian')or {}).get('status')=='exact stepped meridian',coax,46)
assert set(plain)<=Z and stepped<=Z and set(plain).isdisjoint(stepped)
choose(read('periodic.xz'),lambda r:r['status'].startswith('exact whole'),
       lambda r:(r['kind'],1,dict(genus=r['genus'])),5)
choose(read('mixed.xz'),lambda r:r['status']=='exact mixed straight-and-round profile extrusion',
       lambda r:('mixed prism with holes',r['certificates'][0]['faces'],
                 dict(circularThroughHoles=r['certificates'][0]['circularHoles'])),26)
assert len(items)==106 and len({r['file']for r in items.values()})==106
summary=Counter((r['family'],r['cohort'])for r in items.values())
S=sorted(items.values(),key=lambda r:(r['family'],r['version'],r['file']))
print(json.dumps(dict(parts=S,counts=[[*k,n]for k,n in sorted(summary.items())],
    original=sum(r['cohort']=='original'for r in S),net=sum(r['cohort']=='net'for r in S),
    versions=sorted({r['version']for r in S})),sort_keys=True,separators=(',',':')))
