from pathlib import Path
import json,sys

d=Path(sys.argv[1])
o=json.loads((d/'original.json').read_bytes())
n=json.loads((d/'net.json').read_bytes())
assert o['counts']['bothFlanks']==148 and n['counts']['bothFlanks']==2566
assert not n['hits']
(h,i,c,a,z,k,hits,digest),=o['hits']
(role,p,q,starts,sources),=hits
assert role=='exactTyped56ByteTail' and k[role]==k[role+'OwnLeft']==1
assert k[role+'OwnRight']==k[role+'Shifted']==0
(s,)=sources
assert s+56+12==a and q-p==56 and a<p<q<z and len(digest)==64 and len(starts)==1
print(json.dumps([[h,i,p,q,'featureGap.exactPriorNamedTailCopy','outside',a,z,
                   'feature.tail','feature.name',digest]],separators=(',',':')))
