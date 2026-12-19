"""Test whether a source metadata bit or two-value enum selects the minimum grid."""
from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

root,maps,report=map(Path,sys.argv[1:])
cases={}
for row in json.loads(report.read_text())['rows']:
    need={r['floor'] for r in row['bodies'] if r['lo']>=r['hi']}
    if any(b['floor']<24 for b in row['bodies']):
        if need<= {12}:cases[row['file']]=row['code'],12
        # A file-level mode cannot label one body as 24 if another has fewer than 24.
        elif need=={24}:cases[row['file']]=row['code'],0
    elif need=={24}:
        cases[row['file']]=row['code'],24
wanted={'Header2','Config-N','CMgr','Config-N-ModelHeader','Config-N-LWDATA','Config-N-ResolvedFeatures',
        'CnfgObjs','ConfigList','Config-Flags','DocDef','ModelDef','ModelParameters','DocumentSummaryInformation'}
literal=re.compile(rb'\xff\xff(.{4})([A-Za-z_][A-Za-z_0-9]{2,60}_c)',re.S)
data={}
for f in inputs(root,maps):
    if f['sha'] not in cases:continue
    by=defaultdict(list)
    for stream in f['streams']:
        if stream['type'] in wanted:
            by[stream['type']].append(stream['data'])
    data[f['sha']]={k:L[0]for k,L in by.items() if len(L)==1}
GROUP=defaultdict(list)
for h in data:
    if cases[h][1]:GROUP[cases[h][0]].append(h)
GROUP['all']=[h for h in data if cases[h][1]]


def locations(b):
    names=defaultdict(list)
    for m in literal.finditer(b):
        if struct.unpack_from('<H',m[1],2)[0]==len(m[2]):
            names[m[2],m[1][:2]].append(m.end())
    return {k:v[0] for k,v in names.items() if len(v)==1}


rows=[]
for version,ids in GROUP.items():
    histogram=Counter(cases[h][1] for h in ids)
    if histogram[12]<2 or histogram[24]<3:continue
    for family in sorted(set.intersection(*(set(data[h])for h in ids))):
        first=[data[h][family] for h in ids if cases[h][1]==12]
        rest=[data[h][family] for h in ids if cases[h][1]==24]
        loc1=[locations(s)for s in first];loc2=[locations(s)for s in rest]
        common=sorted(set.intersection(*(set(d)for d in loc1+loc2)))
        C=Counter();hits=[]
        def test(label,start1,start2,offsets):
            for off in offsets:
                if any(not 0<=p+off<len(s)for p,s in zip(start1+start2,first+rest)):continue
                a=first[0][start1[0]+off]
                b=rest[0][start2[0]+off]
                diff=a^b
                C['positions']+=1
                if not diff:continue
                bits=diff
                for p,s in zip(start1,first):bits &= ~(a^s[p+off])
                for p,s in zip(start2,rest):bits &= ~(b^s[p+off])
                if bits:hits.append([label,off,bits,a&bits,b&bits])
                if max(a,b)<=7 and all(a==s[p+off]for p,s in zip(start1,first)) and all(b==s[p+off]for p,s in zip(start2,rest)):
                    C['smallEnums']+=1
        width=min(32768,*map(len,first+rest))
        test(None,[0]*len(first),[0]*len(rest),range(width))
        for k in common:test(k[0].decode(),[v[k]for v in loc1],[v[k]for v in loc2],range(-64,129))
        rows.append(dict(version=version,family=family,groups=histogram,anchors=len(common),totals=C,hits=hits))
print(json.dumps(dict(parts=len(data),contradictoryFiles=sorted(h for h in data if not cases[h][1]),caseCounts=Counter(n for c,n in cases.values()),rows=rows),indent=1))
