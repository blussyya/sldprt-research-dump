from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs

rows=defaultdict(list)
for q in json.loads(Path(sys.argv[3]).read_text())['rows']:
    rows[q[0],q[1]].append(q)
stations={c: (len(a),n,set(a)=={3},len(b),e)
          for c,i,n,h,a,b,e in json.loads(Path(sys.argv[4]).read_text())['rows']}
C=Counter();out=[];fields=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    for s in f['streams']:
        i,b=s['id'],s['data']
        if (d,i) not in rows:
            continue
        for _,_,code,p,x,a,z,old_at,at,value,feature,scope,kw,pmi in rows.pop((d,i)):
            cfg=int(re.search(r'Config-(\d+)-ResolvedFeatures',s['name'])[1])
            assert struct.unpack_from('<I',b,at)[0]==value
            kw_checked=(scope=='active' and kw==[value])
            geometry=None
            if d=='c613782b' and feature==107 and cfg in stations:
                columns,total,fixed_multiplicity,turned,errors=stations[cfg]
                independent=(value==columns and fixed_multiplicity and total==3*columns and turned!=columns and not errors)
                geometry=[cfg,columns,total,turned,errors,int(independent)]
                C['patternConfigComparisons']+=1
                C['patternGeometryMatches']+=independent
            if not (kw_checked or (geometry and geometry[-1])):
                if geometry:
                    out.append([d,i,code,p,a,at,value,feature,scope,kw,geometry,0])
                continue
            C['activeKeywordJoins']+=kw_checked
            C['verifiedOriginalValues']+=1
            fields.append([d,i,at,at+4,'numberDimension.integerValue'])
            if at!=old_at:
                assert at==old_at+4 and b[old_at:at]==bytes(4)
                fields.append([d,i,old_at,at,'numberDimension.legacyZeroWordUnknown'])
            out.append([d,i,code,p,a,at,value,feature,scope,kw,geometry,1])
assert not rows
print(json.dumps(dict(counts=C,rows=sorted(out),fields=sorted(fields)),indent=2,sort_keys=True))
