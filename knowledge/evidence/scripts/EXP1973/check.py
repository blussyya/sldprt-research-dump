from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
exec((S/'EXP1745/check.py').read_text().split('prior={')[0])
def sig(v):
    return sha256(json.dumps(v,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def shape_identity(shape):
    if 'refused' in shape:return None
    return sig([shape['dim'],shape['rational'],shape['controls'][2],
                [[d['periodic'],d['degree'],d['nVerts'],d['nKnots'],d['knots'][2],d['mults'],d['original'][2],d['extended'][2]]
                 for d in shape['axis']]])

old=json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']
prior={(r['h'],r['stream'],r['frame']):r for r in old}
residual={}
for line in lzma.open(S/'EXP1969/residual.ndjson.xz','rt'):
    h,s,f,ranges=json.loads(line)
    residual[h,s,f]=set(p for x,y,k,_ in ranges if k=='INTERSECTION_DATA.values' for p in range(x,y))
published=json.load(lzma.open(S/'EXP1745/proof.json.xz'))['rows']
anchors={tuple(r[:3])+(r[3],r[7],r[8]) for r in published if r[11]=='rounded'}
assert len(anchors)==39
uses=defaultdict(list); domain={}; ctr=Counter()
for f in json.load(sys.stdin):
    k=(f['h'],f['stream'],f['frame']); base=prior.pop(k)
    assert f['streamDigest']==base['streamDigest'] and f['expandedDigest']==base['expandedDigest']
    records={r['curve']:r for r in base['records']}
    ids={i:shape_identity(s) for i,s in f['shapes']}
    for i,s in f['shapes']:
        d=ids[i]
        if d and d not in domain:domain[d]=make_shape(s)
    charts=Counter(c['chartId'] for c in f['curves']); data=Counter(c['dataId'] for c in f['curves'])
    for c in f['curves']:
        p=records.pop(c['id']); n=c['count']
        assert p['chart']==c['chartId'] and p['data']==c['dataId'] and p['surfaceOrder']==c['support']
        assert p['positionRange']==c['chart'][:2] and p['dataRange']==c['data'][:2] and p['uvType']==c['kind'] and p['sampleCount']==n
        if c['kind']!=4 or p['extraTupleCount'] or charts[c['chartId']]!=1 or data[c['dataId']]!=1:continue
        raw=bits(c['chart']); uv=bits(c['data'])
        assert len(raw)==3*n and len(uv)==4*n
        for slot,(id,tag) in enumerate(c['support']):
            if tag!='B_SURFACE' or not ids[id] or sum(x[0]==id for x in c['support'])!=1:continue
            support=ids[id]
            for j in range(n):
                point=tuple(raw[3*j:3*j+3])
                words=tuple(uv[4*j+2*slot:4*j+2*slot+2])
                pos=c['data'][0]+8*(4*j+2*slot)
                coarse=sum(all(x in residual[k] for x in range(pos+d,pos+d+8)) for d in [0,8])
                if not all(num(w) is not None for w in (*point,*words)):
                    ctr['invalidRowWords']+=1;continue
                here=(*k,f['config'],f['code'],c['id'],c['chartId'],c['dataId'],id,slot,j,pos,coarse,f['expandedDigest'])
                anchor=(*k,c['id'],slot,j) in anchors
                if anchor:
                    err,sh=domain[support]; assert not err
                    vals=list(map(num,words)); pp=evaluate(sh,*vals)
                    assert pp is not None and pp==evaluate(sh,*vals,alternate=True)==direct_homogeneous(sh,*vals)
                    assert all(rounding_cell(x,w) for x,w in zip(pp,point))
                    ctr['verifiedPositiveControl']+=1
                uses[support,point].append((here,words,anchor))
    assert not records
assert not prior and ctr['verifiedPositiveControl']==39

examples={}; per=Counter(); digest=sha256()
def compare(s,p,uv):
    if domain[s][0]:return domain[s][0],None
    sh=domain[s][1]; v=list(map(num,uv)); q=evaluate(sh,*v)
    if q is None:return 'outside',None
    assert q==evaluate(sh,*v,alternate=True)==direct_homogeneous(sh,*v)
    return ('rounded' if all(rounding_cell(x,w) for x,w in zip(q,p)) else 'miss'),q

for (support,point),group in uses.items():
    if len(group)<2:continue
    ctr['sameBasisSameXYZRepeatGroups']+=1
    roots={(x[0][13],x[0][6],x[0][7]) for x in group}
    if len(roots)<2:ctr['repeatWithinOneRawChartOnly']+=1
    else:ctr['repeatAcrossRawChartsAllRows']+=1
    if not any(x[0][12] for x in group):continue
    ctr['sameBasisSameXYZRepeatGroupsWithCoarse']+=1
    group=sorted(group)
    eligible=[]
    for x,y in combinations(group,2):
        a,b=x[0],y[0]
        # Different source records even when the archive bytes have been copied.
        if (a[13],a[6],a[7])==(b[13],b[6],b[7]):continue
        if not (a[12] or b[12]):continue
        eligible.append((x,y))
    if not eligible:continue
    ctr['repeatedSupportXYZGroups']+=1
    ctr['repeatedSupportXYZUses']+=len(group)
    byUV={uv:compare(support,point,uv) for _,uv,_ in group}
    for x,y in eligible:
        a,u,anchor=x; b,v,other=y
        mate=('differentFile' if a[0]!=b[0] else 'differentFrame' if a[:3]!=b[:3] else 'sameFrameDifferentChart')
        results=tuple(sorted([byUV[u][0],byUV[v][0]]))
        kind=('sameOrderedBits' if u==v else 'sameOrderedNumbers' if list(map(num,u))==list(map(num,v)) else 'differentOrderedNumbers')
        equality=(byUV[u][1]==byUV[v][1] if byUV[u][1] is not None and byUV[v][1] is not None else None)
        key=(mate,kind,*results)
        per[key]+=1
        ctr['allPairs']+=1
        if a[8]!=b[8]:ctr['crossSupportIndexPairs']+=1
        if a[9]!=b[9]:ctr['crossSupportOrderPairs']+=1
        if kind=='differentOrderedNumbers' and equality is True:ctr['differentPairsSameExactEvaluation']+=1
        if anchor or other:ctr['anchoredPairs']+=1
        if results==('miss','rounded'):ctr['competingMissAndRounded']+=1
        row=[a[:13],b[:13],mate,kind,results,equality,anchor,other]
        digest.update((json.dumps(row,separators=(',',':'))+'\n').encode())
        examples.setdefault(':'.join(key),row)
ctr['regularSameBasisXYZRows']=sum(map(len,uses.values()))
ctr['distinctBasisXYZKeys']=len(uses)
ctr['coarseRegularRows']=sum(bool(x[0][12]) for group in uses.values() for x in group)
ctr['ordinaryChartFrames']=len(old)
print(json.dumps({'counts':ctr,'pairCategories':[[*k,n] for k,n in sorted(per.items())],
    'examples':examples,'joinedScopeDigest':digest.hexdigest()},separators=(',',':'),sort_keys=True))
