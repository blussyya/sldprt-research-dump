"""EXP-174. Join every LocalBodies section to the name records and check the entry count."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'EXP170'))
from names import inputs, candidates, features_tag

root,maps,rows,output = map(Path,sys.argv[1:])
bodies = defaultdict(list)
summary = Counter()
groups = Counter()
miss = []
cross = []
joined = []
for d,i,index,j,off,flag,body,definition,attr,field,value,faces,failed in json.loads(rows.read_bytes()):
    key = (d,i,index)
    assert j==len(bodies[key])
    bodies[key].append((off,flag,value))
    assert flag==int(value==0)
    groups['body.'+str(value)] += 1
    summary['noFace'] += int(faces==0)
    summary['flag1Faces' if flag else 'flag0Faces'] += faces
    if failed:
        groups['priorFailure.'+str(value)] += 1
    if value is None:
        assert (definition,attr,field)==(None,None,None)
    else:
        assert min(body,definition,attr,field)>0

for f in inputs(root,maps):
    d = f['sha'][:8]
    local = [s for s in f['streams'] if s['type']=='LocalBodies']
    if not local:
        continue
    summary['files'] += 1
    rf = {s['name'].split('-')[1]:s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures'}
    for s in local:
        summary['streams'] += 1
        mat = re.search(r'Config-(\d+)-FeatureBodies/',s['name'])
        slot = mat[1] if mat else None
        if slot not in rf:
            assert len(rf)==1
            target = next(iter(rf.values()))
            if slot is not None:
                assert len(local)==2 and local[0]['data']!=local[1]['data']
                cross.append([d,s['id'],target['id']])
        else:
            target = rf[slot]
        raw = target['data']
        names = defaultdict(list)
        for x,y,ident,name in candidates(raw,features_tag(raw)):
            names[name].append((x,y,ident))
        b = s['data']
        rows = [(a,z) for a,z,kind,*_ in s['spans'] if kind=='localName']
        assert len(rows)==int.from_bytes(b[:4],'little')
        used = set()
        for index,(a,z) in enumerate(rows):
            assert b[a:a+3]==b'\xff\xfe\xff' and a+4+2*b[a+3]==z
            name = b[a+4:z].decode('utf-16le')
            trimmed = name not in names and name.endswith('_0')
            matches = names[name[:-2] if trimmed else name]
            assert len(matches)==1
            x,y,ident = matches[0]
            assert ident not in used
            used.add(ident)
            data = bodies.pop((d,s['id'],index))
            assert all(flag==data[0][1] and val==data[0][2] for off,flag,val in data)
            first = data[0][0]
            stop = rows[index+1][0] if index+1<len(rows) else len(b)
            assert [off for off,_,_ in data]==[p['start'] for p in s['parts'] if z<p['start']<stop]
            assert first-z in (10,18)
            if first-z==18:
                assert int.from_bytes(b[z+4:z+8],'little')==len(data)
            elif first-z==10:
                assert len(data)==1
            summary['trimmed' if trimmed else 'exact'] += 1
            groups['entry.'+str(data[0][2])] += 1
            if data[0][2] is None:
                miss.append([d,s['id'],index,len(data),ident])
            joined.append([d,s['id'],index,target['id'],x,y,ident,int(trimmed)])
assert not bodies
output.write_text(json.dumps(joined,separators=(',',':'))+'\n')
print(json.dumps(dict(summary=summary,counts=groups,missing=miss,cross=cross),sort_keys=True,indent=2))
