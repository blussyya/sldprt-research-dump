from collections import Counter
from fractions import Fraction as F
import json
import math
import struct
import sys


def words(span, width=8):
    raw=bytes.fromhex(span['word'])
    assert len(raw)==span['end']-span['at'] and len(raw)%width==0
    return [raw[j:j+width] for j in range(0,len(raw),width)]


def unpack(word):
    v=struct.unpack('>d',word)[0]
    assert math.isfinite(v)
    return None if v==-3.14158e13 else F(v)


def vectors(span):
    w=words(span,24)
    assert len(w)==span['count']
    for y in w:
        assert all(unpack(y[k:k+8]) is not None for k in (0,8,16))
    return w


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def read_point(r):
    return [unpack(r[t:t+8]) for t in (0,8,16)]


def frame(s):
    w=s['values']
    O=tuple(map(F,w.get('pvec',w.get('centre'))))
    A=tuple(map(F,w.get('normal',w.get('axis'))))
    X=tuple(map(F,w['x_axis']))
    return O,A,X,cross(A,X),dot(A,A)==dot(X,X)==1 and dot(A,X)==0


counts=Counter()
axes=Counter()
limits=Counter()
layouts=Counter()
frames=[]
for f in json.load(sys.stdin):
    C={x['index']:x for x in f['C']}
    ch={x[0]:x[1] for x in f['charts']}
    records=[]
    spans=[]
    for d in f['data']:
        assert len(d['refs'])==1 and d['refs'][0][0::2]==['INTERSECTION','intersection_data']
        curve=d['refs'][0][1]
        c=C.pop(curve)
        z=c['chart']; n=z['n']; chart=vectors(z['position'])
        assert n==z['chartCount'] and n==len(chart) and z['parsedXYZMatches']
        assert ch.pop(z['index'])==[['INTERSECTION',curve,'chart']]
        assert len(c['surfaces'])==2 and all(s['kind'] for s in c['surfaces'])
        assert all(l and l['type'] in 'LBHT' for l in c['limits'])
        counts['nativeCurves']+=1
        counts['compact12Or11F64Rows']+=int(z['position']['end']-z['position']['at']!=n*24)
        values=words(d['values'])
        assert len(values)==d['values']['count']
        ty=d['type']
        assert words(d['typeSpan'],1)==[bytes([ty])]
        k=2 if ty==3 else 4
        assert ty in [3,4] and len(values)%k==0
        pTail=len(values)//k-n
        assert pTail==0 or (ty==4 and pTail==1 and c['limits'][1]['type']=='T')
        if ty==3:
            assert c['surfaces'][0]['kind']=='BLEND_BOUND' and c['surfaces'][1]['kind'] in ['CONE','CYLINDER']
        layouts[(ty,k,pTail)]+=1
        counts['uvNullWords']+=sum(unpack(w) is None for w in values)
        counts['uvZeroWords']+=sum(unpack(w)==0 for w in values)
        lg=[]
        verified=set()
        for slot,l in enumerate(c['limits']):
            for j,r in enumerate(vectors(l['position'])):
                same=[i for i,p in enumerate(chart) if p==r]
                target=0 if slot==0 else n-1
                key=(slot,l['type'],j)
                limits[(*key,'checked')]+=1
                limits[(*key,'sameAny')]+=bool(same)
                limits[(*key,'sameExpectedEdge')]+=target in same
                verified.update(same)
                lg.append([slot,l['index'],l['type'],j,same])
        if pTail:
            assert len(c['limits'][1]['position']['word'])==96
            assert lg[-1][2]=='T' and lg[-1][3]==1 and n-1 in lg[-1][4]
            counts['extraTupleAfterChartRows']+=1
        claims=[]
        proof_rows={}
        for i,s in enumerate(c['surfaces']):
            label=s['kind']
            if label not in ('PLANE','CYLINDER','CONE') or ty==3:
                continue
            O,A,X,Y,unit=frame(s)
            if not unit:
                axes[(i,label,'nonunitRecords')]+=1
                continue
            axes[(i,label,'unitRecords')]+=1
            for j,r in enumerate(chart):
                p=read_point(r)
                off=[x-y for x,y in zip(p,O)]
                subrow=values[k*j:k*(j+1)]
                row=[unpack(x) for x in subrow]
                geometry=[('u',2*i,dot(off,X)),('v',2*i+1,dot(off,Y))] if label=='PLANE' else [('axial',2*i+1,dot(off,A))]
                per=[]
                for role,col,g in geometry:
                    a=(i,label,role)
                    axes[a+('checked',)]+=1
                    if row[col] is None:
                        axes[a+('null',)]+=1
                    if row[col]==0:
                        axes[a+('zero',)]+=1
                    if row[col]!=g:
                        continue
                    axes[a+('exact',)]+=1
                    if g==0 or any(x==g for column,x in enumerate(row) if column!=col):
                        axes[a+('zeroOrAmbiguousExact',)]+=1
                        continue
                    axes[a+('uniqueNonzeroExact',)]+=1
                    index=k*j+col
                    start=d['values']['at']+index*8
                    claims.append([j,col,role,i,start,start+8])
                    per.append(role)
                    spans.append([start,start+8,'intersectionData.exact'+label.title()+role.title()])
                if label=='PLANE' and row[2*i]==dot(off,X) and row[2*i+1]==dot(off,Y) and dot(off,A)==0:
                    assert all(O[k]+row[2*i]*X[k]+row[2*i+1]*Y[k]==p[k] for k in range(3))
                    counts['exactPlaneReconstructionRowUses']+=1
                    verified.add(j)
                    proof_rows.setdefault(j,[]).append(i)
        counts['allChartRows']+=n
        counts['witnessedChartRows']+=len(verified)
        counts['allRowsWitnessedCharts']+=len(verified)==n
        for j in sorted(verified):
            st=z['position']['at']+24*j
            spans.append([st,st+24,'intersectionChart.witnessedCompactPosition'])
        counts['witnessedUvWords']+=len(claims)
        records.append({'curve':curve,'chart':z['index'],'data':d['index'],'uvType':ty,'sampleCount':n,
           'positionRange':[z['position']['at'],z['position']['end']],
           'dataRange':[d['values']['at'],d['values']['end']],
           'dataTypeRange':[d['typeSpan']['at'],d['typeSpan']['end']],
           'surfaceOrder':[[s['index'],s['kind']] for s in c['surfaces']],
           'extraTupleCount':pTail,'limitWitnesses':lg,'exactPlaneReconstructionRows':proof_rows,
           'exactUnambiguousProjectionWords':claims,'positionRowsWithWitness':sorted(verified)})
    assert not C and not ch
    ranges=sorted(set(tuple(s) for s in spans))
    assert all(ranges[j-1][1]<=ranges[j][0] for j in range(1,len(ranges)))
    frames.append({**{k:f[k] for k in ['h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest']},
                   'records':records,'candidateSpans':ranges})
assert len(frames)==14 and counts['nativeCurves']==348 and not counts['compact12Or11F64Rows']
assert counts['allChartRows']*24==106152
assert sum(r['dataRange'][1]-r['dataRange'][0] for f in frames for r in f['records'])==141312
out={'counts':counts,'bounds':{'positionCandidateBytes':counts['witnessedChartRows']*24,'uvCandidateBytes':counts['witnessedUvWords']*8},
     'axes':[[*x,y] for x,y in sorted(axes.items())],'limits':[[*x,y] for x,y in sorted(limits.items())],
     'layouts':[[*x,y] for x,y in sorted(layouts.items())],'frames':frames}
print(json.dumps(out,separators=(',',':'),sort_keys=True))
