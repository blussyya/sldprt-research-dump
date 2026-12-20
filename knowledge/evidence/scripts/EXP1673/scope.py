"""Select exact earlier name anchors and gaps for the native slot check."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys
S=Path(sys.argv[1])
gaps=json.load(open(sys.argv[2]))
ref=defaultdict(list)
for h,i,p,t,n,words,pairs in json.load(lzma.open(S/'EXP1160/original-copied-native-words.json.xz')):
    ref[h,i,p+4*n].append((p-16,t,words))
# The first integer word follows the checked 16-byte name prefix.
out=[]
for g in gaps:
    if (g['k'],g['pre'],g['post'])!=('Config-N-ResolvedFeatures','checkedCopiedName.nativeWord7','topologyComponent.innerTag'):continue
    for h,i,c,a,z in g['rows']:
        offsets={(9000,126):[23,27,60],(11000,221):[24],(7000,327):[20,36,243]}.get((c,z-a),[])
        if offsets:out.append(dict(file=h,stream=i,code=c,start=a,end=z,offsets=offsets,names=ref[h[:8],i,a]))
print(json.dumps(dict(rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['start']))),sort_keys=True,separators=(',',':')))
