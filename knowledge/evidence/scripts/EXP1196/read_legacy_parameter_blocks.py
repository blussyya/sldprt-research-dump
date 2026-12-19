"""Read the older parameter markers and check where the later tail begins."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'EXP183'))
from arrays import inputs

ONE=struct.pack('<d', 1)
NEG=struct.pack('<d', -1)
EMPTY=bytes.fromhex('fffeff00')
PAIR=struct.pack('<Ii', 0, -1)
MARK=struct.pack('<Iii', 0, -1, -1)
PATTERN=re.compile(re.escape(EMPTY))
SHIFTS=(-4,-2,2,4)


def main(root,maps,proof,original):
    data=json.loads(lzma.decompress(proof.read_bytes()) if proof.suffix=='.xz' else proof.read_text())
    wanted=defaultdict(list)
    if original:
        for h,c,i,k,a,z,left,right,_ in data['rows']:
            if left=='checkedCopiedName.nativeWord7' and right=='parameterLeadIn.prefixWordsUnknown':
                wanted[h[:8],i].append((a,z))
    else:
        for h,i,c,p,*_ in data['rows']:
            wanted[h,i].append((max(0,p-950),p-22))
    stats=Counter()
    forms=Counter()
    records=[]
    vertex_proof=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        code=f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            for a,z in wanted.pop((h,i),()):
                stats['boundedLeadIns']+=1
                found=[]
                for m in PATTERN.finditer(b,max(a+126,z-300),z-128):
                    p=m.start()
                    if not (b[p+62:p+70]==b[p+120:p+128]==ONE):
                        continue
                    flags=[q for q in (38,42,46) if b[p-q:p-q+12]==MARK]
                    den=[q for q in (82,86,90) if b[p-q:p-q+8]==NEG]
                    bases=[q for q in (118,122,126) if b[p-q:p-q+8]==ONE]
                    matches=[(u,v,w) for u in bases for v in den for w in flags
                             if u-v in (32,36) and v-w in (44,48)]
                    if len(matches)==1:
                        found.append((p,*matches[0]))
                stats['ambiguous']+=len(found)>1
                if len(found)!=1:
                    continue
                p,u,v,w=found[0]
                stats['checked']+=1
                tail=p+184<=z and b[p+176:p+184]==PAIR
                stats['lastMarker']+=tail
                stats['lastMarkerOldCodes']+=tail and code<11000
                stats['missingLastMarkerLaterCodes']+=not tail and code>=11000
                stats['earlyPairAt156']+=p+164<=z and b[p+156:p+164]==PAIR
                checks=[(p-u,ONE),(p-v,NEG),(p-w,MARK),(p,EMPTY),(p+62,ONE),(p+120,ONE)]
                if tail:
                    checks.append((p+176,PAIR))
                stats['shiftedMarkerHits']+=sum(b[k+j:k+j+len(x)]==x for k,x in checks for j in SHIFTS)
                triple=struct.unpack_from('<3d',b,p+4)
                components=sum(abs(q)>1e-12 for q in triple)
                if all(map(math.isfinite,triple)) and components>=2:
                    vertex_proof.append([h,i,code,z+22,p-198,components])
                forms[code,z-p,u,v,w,tail]+=1
                records.append([h,i,code,z,p,u,v,w,tail])
    assert not wanted
    print(json.dumps(dict(counts=stats,forms=[[*k,v] for k,v in sorted(forms.items())],
                          rows=sorted(records),vertexRows=sorted(vertex_proof)),indent=2,sort_keys=True))


if __name__=='__main__':
    args=sys.argv[1:]
    main(*map(Path,[v for v in args if v!='--original']),original='--original' in args)
