"""Check each original wire marker against the published extracted atlas."""
import importlib.util
import json
from pathlib import Path
import sys

base=Path(sys.argv[1]).absolute()
spec=importlib.util.spec_from_file_location('wire_atlas',base/'coverage.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

targets={}
for r in json.load(open(sys.argv[2]))['rows']:
    key=r['h'][:8],r['i']
    a=r['a']
    spans=[(a-5,a-1,'archivedWire.frameBytesPlusOneLE32'),(a-1,a,'archivedWire.frameLeadUnknown')]
    if r.get('nameClassStart') is not None:
        spans+=[(r['nameClassStart'],r['archiveNode'],'archivedWire.helixLiteralClass')]
    targets.setdefault(key,[]).extend((r['h'],a,p,z,t) for p,z,t in spans)
size={}
for h,data in audit.read(186,'atlas').items():
    for i,(k,n,*_) in enumerate(data[4]):
        if (h[:8],i) in targets:
            assert k=='Config-N-ResolvedFeatures'
            size[h[:8],i]=n
M={(h,i):R for h,i,R in audit.read(186,'ledger') if (h,i) in targets}
for exp in audit.ATLAS_DELTAS:
    for h,i,j,patch in audit.checked(exp,'delta'):
        if j is None and (h,i) in M:
            M[h,i]=audit.merge(M[h,i],patch,size[h,i])
out=[]; proposed=[]
for key,ls in sorted(targets.items()):
    for h,a,p,z,t in sorted(ls):
        old=[[max(p,u),min(z,v),name] for u,v,name,*_ in M[key] if u<z and p<v]
        assert sum(v-u for u,v,n in old)==z-p
        out.append([h,key[1],a,p,z,t,old])
        if old==[[p,z,'outside']]:
            proposed.append([h,key[1],p,z,t])
print(json.dumps(dict(checked=out,proposed=proposed),sort_keys=True,separators=(',',':')))
