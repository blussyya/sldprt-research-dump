"""EXP-521. Test whether bend-line point-use words agree on endpoint pairs."""
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
import json
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,434)]
from arrays import arrays,inputs,u16,u32
from flat_pattern_point_use import literal,BEND


def report(root,maps):
    counts=defaultdict(Counter)
    histogram=Counter()
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        g=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            for a,z,points,lines,arcs,_ in arrays(b,code):
                name=literal(b,a-185)
                if not name or not BEND.fullmatch(name):
                    continue
                words=[u16(b,r[3]+20) for r in points]
                pairs=defaultdict(list)
                for r in lines:
                    x,y=struct.unpack_from('<HH',b,r[3])
                    if max(x,y)>=len(points):
                        g["outOfRangeLineEndpoints"]+=1
                        g["outOfRangeEndpointsFlagged"]+=bool(u32(b,r[4])&1)
                        g["outOfRangeEndpointsFFFF"]+=x==0xffff or y==0xffff
                        continue
                    pairs[tuple(sorted((x,y)))].append((u32(b,r[4])&1,
                             u32(b,r[1]),u32(b,r[1]+4),x,y))
                g['arrays']+=1
                g['points']+=len(points)
                g['lines']+=len(lines)
                g['arcs']+=len(arcs)
                endpoints=Counter(v for pp in pairs for v in pp)
                g['pointsPerPairPartition']+=len(endpoints)==len(points) and all(x==1 for x in endpoints.values())
                checked=[]
                ratios=set()
                for (x,y),rr in sorted(pairs.items()):
                    active=[r for r in rr if not r[0]]
                    g['pairs']+=1
                    g['pairWordsEqual']+=words[x]==words[y]
                    g['pairWordsAtLeastMultiplicity']+=min(words[x],words[y])>=len(rr)
                    g['flaggedOnlyPairs']+=not active
                    g['flaggedOnlyPairsWithPositiveUse']+=not active and (words[x]>0 or words[y]>0)
                    g['doubleSerializedPairs']+=len(rr)==2
                    g['doublePairsWithSameDirection']+=len(rr)==2 and rr[0][3:]==rr[1][3:]
                    g['doublePairsWithSamePNumber']+=len(rr)==2 and rr[0][1]==rr[1][1]
                    g['doublePairsWithDifferentLineIds']+=len(rr)==2 and rr[0][2]!=rr[1][2]
                    if words[x]==words[y]:
                        ratios.add(Fraction(words[x],len(rr)))
                    histogram[len(rr),words[x]]+=1
                    checked.append([x,y,len(rr),len(active),words[x],words[y]])
                for row,next_row in zip(checked,checked[1:]):
                    g['nextPairControlCompared']+=1
                    g['nextPairControlSameWord']+=row[-2]==next_row[-1]
                g['arraysWithOneMultiplier']+=bool(pairs) and len(ratios)==1
                # The trailer aggregate was located separately in EXP-272.
                tail=z+(188 if code<=9000 else 192)
                bias=u32(b,tail)-1-sum(r[-2] for r in checked)
                g['trailerWordEqualsOnePlusSumOverPairs']+=bias==0
                result.append([d,i,code,a,z,tail,bias,checked])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},
                wordByMultiplicity=[[*k,v] for k,v in sorted(histogram.items())],arrays=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
