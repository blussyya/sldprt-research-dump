"""Check the two typed membership slots against current expanded ranges."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import coverage as atlas

proof = json.loads(Path(sys.argv[2]).read_text())
row, = [r for r in proof if r['h'].startswith('d0d61cde')]
a,z = row['exactPair']['offsets']
assert z-a == 4 and not row['exactPair']['little'] and row['exactPair']['values']==[1,0]
assert row['exactPair']['attrChanges']==dict(FACE_ID_2001=84,BODY_IN_LIGHTWEIGHT_PERM=1)
wanted={}
for scope in row['scopes']:
    q, = [q for q in scope['rows'] if q['kind']=='local' and any(b['atom']==107 for b in q['bodies'])]
    wanted[q['start'],q['end'],q['expanded']] = q
streams=atlas.read(186,'atlas')[row['h']][4]
ranges={}
extent={}
for i,(kind,_,parts) in enumerate(streams):
    if kind!='LocalBodies':continue
    for j,part in enumerate(parts):
        qa,qz,_,_,n,*_=part
        if (qa,qz,n) in wanted:
            ranges[i,j]=part[-1]
            extent[i,j]=n
assert len(ranges)==len(wanted)==2
d=row['h'][:8]
for exp in atlas.ATLAS_DELTAS:
    for h,i,j,patch in atlas.checked(exp,'delta'):
        if h==d and (i,j) in ranges:
            ranges[i,j]=atlas.merge(ranges[i,j],patch,extent[i,j])
rows=[]
for (i,j),existing in sorted(ranges.items()):
    assert [k for p,q,k,*_ in existing if p<=a<z<=q]==['plain']
    patch=[[a,z,'nativeLocalBody.membershipInt32BE',1623,'plain']]
    atlas.merge(existing,patch,extent[i,j])
    rows.append([d,i,j,patch])
print(json.dumps(rows,separators=(',',':')),end='')
