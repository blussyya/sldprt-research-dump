"""Check named CnfgObjs tolerance rows against separately indexed dimensions."""
import collections as C
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET

S,ROOT,PROOF,MEM=map(Path,sys.argv[1:])
sys.path[:0]=[str(Path(__file__).resolve().parent),str(S/'EXP458')]
from records import stream
from named_scalars import candidates,features_tag,generic,database
A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
W=C.defaultdict(list)
for r in json.load(PROOF.open())['items']:W[r['h']].append(r)
M={x['h']:x['sel']for x in json.load(MEM.open())['rows'] if x['h'] in W}
sums=C.Counter();out=[]
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    if h not in W:continue
    code,_,_,p,ss=A[h]
    def one(label):
        i,=[i for i,(k,_,_) in enumerate(ss) if k==label]
        return i,stream(raw,p,i)
    _,b=one('CnfgObjs');iRF,rf=one('Config-N-ResolvedFeatures')
    _,K=one('KeyWords')
    index=C.defaultdict(list); names={}
    for el in ET.fromstring(K[K.index(b'<'):]).iter():
        if not el.get('id') or not el.get('Name'):continue
        k=int(el.get('id'));n=el.get('Name'); names[k,n]=True
        index[k].append((n,[y.get('Name') for y in el.findall('Dimension')]))
    tag=features_tag(rf)
    nodes=sorted((a,i,n)for a,_,i,n in candidates(rf,tag) if (i,n) in names)
    owner=C.defaultdict(list)
    for j,(a,i,n) in enumerate(nodes):owner[i].append((a,n,nodes[j+1][0] if j+1<len(nodes) else len(rf)))
    values=list(generic(rf,tag,code))
    mode=M[h]; strict=bool(mode['headerCount']==1 and mode['managerCount']==1 and mode['managerRosterAgrees'] and mode['active']==mode['stamps']==mode['ids'] and mode['ids']==[mode['selected']])
    idx=C.defaultdict(list)
    pmi=[j for j,(k,_,_) in enumerate(ss) if k=='PMISemanticDataDB']
    if len(pmi)==1:
        j=pmi[0]
        for row in database(dict(type='PMISemanticDataDB',data=stream(raw,p,j),parts=[],totals={'outside':ss[j][1]}),C.Counter())[0].values():
            if b'cadText' in row and len(row.get(b'dimItems',[]))==1:
                dim=row[b'dimItems'][0]
                idx[row[b'cadText'].decode()].append(dim)
    for g in W.pop(h):
        ident=g['feature']; rr=[]
        for t,a,z,lit,digest in g['rows']:
            from records import string
            end,name=string(b,a)
            assert end==z and hashlib.sha256(b[z:z+30]).hexdigest()==digest
            label=[n for n,ds in index[ident] if name in ds]
            named=[(v,n) for first,n,last in owner[ident] for q,_,v,n0,_ in values if first<q<last and n0==name]
            hit=[r for n,_ in index[ident] for r in idx.get(name+'@'+n,[])]
            sums['rows']+=1
            sums['boundConfig']+=strict
            sums['exactKeywordDimension']+=len(label)==1
            sums['exactRFNamedScalar']+=len(named)==1
            sums['boundExactRFNamedScalar']+=strict and len(named)==1
            sums['pmiExactLabelDiagnostic']+=len(hit)==1
            sums['pmiSameConfig']+=strict and len(hit)==1
            for v,_ in named if strict else ():
                sums["boundNominalExactNonzero"]+=any(rf[v:v+8]==b[z+d:z+d+8] and any(rf[v:v+8]) for d in range(23))
                sums["boundNamedInlineToleranceLiteral"]+=b"moDimTolerance_c" in rf[v+8:v+35]
            sums['pmiWithVariationDiagnostic']+=len(hit)==1 and bool(hit[0].get(b'maxVariation') or hit[0].get(b'minVariation'))
            rr.append([z,len(label),[v for v,_ in named],len(hit)])
        out.append([h,g['stream'],iRF,ident,mode['selected'],strict,len(pmi),rr])
assert not W
print(json.dumps(dict(counts=sums,rows=sorted(out)),sort_keys=True,separators=(',',':')))

