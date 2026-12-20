"""Propose only ranges checked by the configuration slot replay."""
import hashlib
import json
import sys
from pathlib import Path

proof, atlas_scripts=map(Path,sys.argv[1:])
sys.path.insert(0,str(atlas_scripts.resolve()))
from coverage import ATLAS_DELTAS,checked

data=json.loads(proof.read_text())
ranges={}
for h,i,c,a,z,start,end,packets in data['rows']:
    if h.startswith('118a3cb0'):continue
    assert h[:8] in ('289756ce','629adcec','70477058') and c==9000 and end==z
    fields=ranges.setdefault((h[:8],i,None),[])
    for p,slot,kind,target,dest,owner,ok in packets:
        assert start<=p<p+14<=end and ok and dest==owner
        assert kind=={'part':128,'parameter':8}[target[1]] and 0<slot<0x8000
        fields.extend(((p,p+2,'cnfgCObjectRef.earlierObjectSlotLE16'),
                       (p+2,p+12,'cnfgCObjectRef.packetMiddleUnknown'),
                       (p+12,p+14,'cnfgCObjectRef.targetKindLE16')))
for n in ATLAS_DELTAS:
    if n<=1452:continue
    for h,i,j,patch in checked(n,'delta'):
        for a,z,*_ in patch if (h,i,j) in ranges else ():
            assert all(z<=x or a>=y for x,y,_ in ranges[h,i,j])
out=[]; counted={}
for (h,i,j),fields in sorted(ranges.items()):
    fields.sort()
    assert all(x[1]<=y[0] for x,y in zip(fields,fields[1:]))
    out.append([h,i,j,fields])
    for a,z,label in fields:counted[label]=counted.get(label,0)+z-a
assert sorted(counted.values())==[308,308,1540]
print(json.dumps(dict(ranges=out,bytes=counted,sourceSHA256=hashlib.sha256(proof.read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))


