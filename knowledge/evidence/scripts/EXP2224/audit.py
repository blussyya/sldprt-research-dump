from collections import Counter,defaultdict
import json,lzma
from pathlib import Path
import sys

S=Path(sys.argv[1])
def read(n,p):
    f=S/f'EXP{n}'/p
    b=f.read_bytes()
    return json.loads(lzma.decompress(b) if p.endswith('.xz') else b)

R=read(1448,'checked.json.xz')
I=read(2082,'inventory.json')
D=read(2175,'directory.json')
F={r['h']:r for r in R['rows']}
assert len(F)==len(R['rows'])==1217
assert Counter(x['group'] for x in F.values())=={'original':217,'net':1000}
assert D['found']==len(F) and not D['noDirectory']
absent={q['h']:q for q in D['rows']}
assert len(absent)==len(D['rows'])==27 and absent.keys()<=F.keys()
for h,m in absent.items():
    f=F[h]
    assert m['code']==f['code'] and m['config']==f['sel']['selected']
assert len(I['solids'])==133 and len(I['sheets'])==15
other=[];sold=defaultdict(list);sht=defaultdict(list)
for family,out in [('solids',sold),('sheets',sht)]:
    for p in I[family]:
        h=p['fileSHA256'];n=p['saveCode'];x=F.get(h)
        out[n].append(p)
        if x is None:
            other.append(dict(h=h,family=family,saveCode=n,corpus=p['corpus']))
            continue
        assert x['code']==n and x['group']==p['corpus']
        assert x['sel']['selected']==p['config']
assert len(other)==2 and all(q['family']=='solids' and q['corpus']=='independentPublic' for q in other)
H=defaultdict(list)
for f in F.values():H[f['code']].append(f)
assert len(H)==23
rows=[]
for n,A in sorted(H.items()):
    d=[o['h'] for o in A if o['h'] in absent]
    fields=Counter(o['sel']['why'] for o in A)
    solidFiles={p['fileSHA256'] for p in sold[n]}
    sheetFiles={p['fileSHA256'] for p in sht[n]}
    c=Counter(o['group'] for o in A)
    row=dict(saveCode=n,sourceFiles=len(A),sourcesByCorpus=dict(c),selectionLabels=dict(fields),
             primaryReportedFaceCountPositive=sum(bool(o.get('primaryFaces')) for o in A),
             primaryReportedFaceCountMissing=sum('primaryFaces' not in o for o in A),
             localKeptFaceCountPositive=sum(bool(o.get('localKeptFaces')) for o in A),
             exactSolidBodies=len(sold[n]),exactSolidFiles=len(solidFiles),
             exactSolidFilesInRoster=len(solidFiles&F.keys()),
             exactOpenSheets=len(sht[n]),exactSheetFiles=len(sheetFiles),
             noKnownNamedDisplayList=len(d),noKnownNamedDisplayListExactSolid=len(solidFiles&set(d)),
             noKnownNamedDisplayListExactSheet=len(sheetFiles&set(d)))
    rows.append(row)
missing=[x['saveCode'] for x in rows if not x['exactSolidBodies']]
assert missing==[629,1500,1950,18000]
assert sum(r['noKnownNamedDisplayListExactSolid'] for r in rows)==3
assert sum(r['exactSolidBodies'] for r in rows)==133
v=[]
for x in sorted(H[18000],key=lambda x:(x.get('primaryFaces',10**9),x['h'])):
    n=x['native']
    v.append(dict(h=x['h'],group=x['group'],config=x['sel']['selected'],selection=x['sel']['why'],
                  primaryFaces=x.get('primaryFaces'),localKeptFaces=x.get('localKeptFaces'),
                  primaryUnreadable=x.get('primaryUnreadable'),native=n,
                  noKnownNamedDisplayList=bool(x['h'] in absent)))
assert len(v)==16
print(json.dumps(dict(rows=rows,sourceFiles=len(F),saveCodes=len(H),independentOutsideRoster=other,
    noWholeSolidSaveCodes=missing,code18000=v),sort_keys=True,separators=(',',':')))
