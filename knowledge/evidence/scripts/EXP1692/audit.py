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
raw=json.load(sys.stdin)
group=sys.argv[1]
for f in raw['rows']:
    C={x['index']:x for x in f['C']}
    ch={x[0]:x[1] for x in f['charts']}
    records=[]
    spans=[]
    dataOwner={}
    for d in f['data']:
        assert len(d['refs'])==1 and d['refs'][0][0::2]==['INTERSECTION','intersection_data']
        owner=d['refs'][0][1]
        assert owner not in dataOwner
        dataOwner[owner]=d
    for curve,c in C.items():
        d=dataOwner.pop(curve,None)
        z=c['chart']; n=z['n']; chart=vectors(z['position'])
        assert n==z['chartCount'] and n==len(chart) and z['parsedXYZMatches']
        assert ch.pop(z['index'])==[['INTERSECTION',curve,'chart']]
        assert len(c['surfaces'])==2 and all(s['kind'] for s in c['surfaces'])
        assert all(l and l['type'] in 'LBHT' for l in c['limits'])
        counts['nativeCurves']+=1
        if d is None:
            assert not any(q['field']=='intersection_data' for q in c['pointers'])
            counts['noCompanionData']+=1
            ty=k=pTail=0
            values=[]
        else:
            assert [q['target'] for q in c['pointers'] if q['field']=='intersection_data']==[d['index']]
            values=words(d['values'])
            assert len(values)==d['values']['count']
            ty=d['type']
            assert words(d['typeSpan'],1)==[bytes([ty])]
            k=2 if ty in (2,3) else 4
            assert ty in [2,3,4] and len(values)%k==0
            pTail=len(values)//k-n
            assert pTail==0 or (pTail==1 and any(l['type']=='T' for l in c['limits']))
            counts['uvNullWords']+=sum(unpack(w) is None for w in values)
            counts['uvZeroWords']+=sum(unpack(w)==0 for w in values)
        layouts[(ty,k,pTail)]+=1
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
            for l in lg:
                if l[2]=='T' and l[3]==1:
                    counts['extraTupleTBranchCopies']+=bool(l[4])
            counts['extraTupleInData']+=1
        claims=[]
        proof_rows={}
        for i,s in enumerate(c['surfaces']):
            label=s['kind']
            if label not in ('PLANE','CYLINDER','CONE') or not ty or ty==2 and i!=0 or ty==3 and i!=1:
                continue
            if pTail and c['limits'][0]['type']=='T':
                axes[(ty,i,label,'startTArrayAlignmentUnassigned')]+=1
                continue
            base=2*i if k==4 else 0
            O,A,X,Y,unit=frame(s)
            if not unit:
                axes[(ty,i,label,'nonunitRecords')]+=1
                continue
            axes[(ty,i,label,'unitRecords')]+=1
            for j,r in enumerate(chart):
                p=read_point(r)
                off=[x-y for x,y in zip(p,O)]
                subrow=values[k*j:k*(j+1)]
                row=[unpack(x) for x in subrow]
                geometry=[('u',base,dot(off,X)),('v',base+1,dot(off,Y))] if label=='PLANE' else [('axial',base+1,dot(off,A))]
                per=[]
                for role,col,g in geometry:
                    a=(ty,i,label,role)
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
                if label=='PLANE' and row[base]==dot(off,X) and row[base+1]==dot(off,Y) and dot(off,A)==0:
                    assert all(O[k]+row[base]*X[k]+row[base+1]*Y[k]==p[k] for k in range(3))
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
        records.append({'curve':curve,'chart':z['index'],'data':d['index'] if d else None,'uvType':ty,'sampleCount':n,
           'positionRange':[z['position']['at'],z['position']['end']],
           'dataRange':[d['values']['at'],d['values']['end']] if d else None,
           'dataTypeRange':[d['typeSpan']['at'],d['typeSpan']['end']] if d else None,
           'surfaceOrder':[[s['index'],s['kind']] for s in c['surfaces']],
           'extraTupleCount':pTail,'limitWitnesses':lg,'exactPlaneReconstructionRows':proof_rows,
           'exactUnambiguousProjectionWords':claims,'positionRowsWithWitness':sorted(verified)})
    assert not dataOwner and not ch
    ranges=sorted(set(tuple(s) for s in spans))
    assert all(ranges[j-1][1]<=ranges[j][0] for j in range(1,len(ranges)))
    frames.append({**{k:f[k] for k in ['h','i','c','a','end','rf','expanded','width','schema']},
                   'records':records,'candidateSpans':ranges})
out={'group':group,'readGate':raw['counts'],'counts':counts,'bounds':{'positionCandidateBytes':counts['witnessedChartRows']*24,'uvCandidateBytes':counts['witnessedUvWords']*8},
     'axes':[[*x,y] for x,y in sorted(axes.items())],'limits':[[*x,y] for x,y in sorted(limits.items())],
     'layouts':[[*x,y] for x,y in sorted(layouts.items())],'frames':frames}
print(json.dumps(out,separators=(',',':'),sort_keys=True))
