"""Join meridian certificates and reject complementary paths as the finite edge."""
import json
import lzma
from pathlib import Path
import sys

def rows(p):
    p=Path(p)
    r=lzma.open(p,'rt')if p.suffix=='.xz'else p.open()
    with r:
        return list(map(json.loads,r))

def key(r):
    return r['h'],r['edge']

def vertex(r):
    return max(r['startVertexDistanceMetresUpper'],r['endVertexDistanceMetresUpper'])

base,control,parallel,perp=map(rows,sys.argv[1:])
earlier={key(r)for r in parallel+perp if r['status']=='certified'}
assert len(base)==226 and len(earlier)==147
certain=[r for r in base if r['status']=='certified meridian graph']
keep={key(r):r for r in certain if vertex(r)<=1e-9}
added=[r for k,r in keep.items()if k not in earlier]
assert len(certain)==32 and len(keep)==30 and len(added)==21
assert all(r['chartWindowAmbiguous']==0 and (r['maxChartMetresUpper']or 0)<2e-16 for r in keep.values())
assert set(map(key,control))==set(keep)
complement={key(r):r for r in control if r['status']=='certified meridian graph'}
assert len(complement)==16
assert all(vertex(r)<=1e-9 and r['insideChart']==0 and r['outsideChart']==keep[k]['insideChart']>0
    and abs(r['meridianSpanRadiansUpper']+keep[k]['meridianSpanRadiansUpper']-6.283185307179586)<1e-12
    for k,r in complement.items())
print(json.dumps({
 'certifiedGraphs':len(certain),'finiteVertexComparison':len(keep),'previouslyCertified':len(keep)-len(added),
 'newFiniteKeys':sorted(map(key,added)),'newMaxVertexMetresUpper':max(map(vertex,added)),
 'complementControls':len(complement),'complementExcludedChartPoints':sum(r['outsideChart']for r in complement.values()),
 'newInRangeChartPoints':sum(r['insideChart']for r in added),
 'newOutOfRangeChartPoints':sum(r['outsideChart']for r in added),
 'newMaxChartMetresUpper':max(r['maxChartMetresUpper']or 0 for r in added),
 'newWithChartMaxVertexMetresUpper':max(vertex(r)for r in added if r['insideChart']),
 'maxRefusedVertexMetresUpper':max(vertex(r)for r in certain if key(r)not in keep)
},separators=(',',':'),sort_keys=True))
