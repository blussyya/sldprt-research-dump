"""Recover exact ModelStamps-word0-to-end intervals from the latest static atlas."""
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

evidence=Path(sys.argv[1]).absolute()
coverage_path=evidence/'EXP1702/coverage.py'
spec=spec_from_file_location('current_static_atlas',coverage_path)
atlas=module_from_spec(spec);spec.loader.exec_module(atlas)
assert Path(atlas.__file__).absolute()==coverage_path and atlas.ATLAS_DELTAS[-1]==1702
family={'Header2','Config-N-ModelHeader'}
streams={(h[:8],i):(h,c,k,n) for h,(c,_,_,_,rows) in atlas.read(186,'atlas').items()
         for i,(k,n,_) in enumerate(rows) if k in family}
data={(h,i):rows for h,i,rows in atlas.read(186,'ledger') if (h,i) in streams}
for number in atlas.ATLAS_DELTAS:
    for h,i,j,patch in atlas.checked(number,'delta'):
        if j is None and (h,i) in data:
            data[h,i]=atlas.merge(data[h,i],patch,streams[h,i][-1])
rows=[]
for slot,seq in data.items():
    h,code,kind,n=streams[slot]
    assert seq[-1][1]==n
    if len(seq)>1 and seq[-1][2]=='outside' and seq[-2][2]=='headerStamp.modelStampsWord0CopyLE32':
        rows.append([h,slot[1],code,kind,*seq[-1][:2]])
print(json.dumps(sorted(rows),separators=(',',':')))
