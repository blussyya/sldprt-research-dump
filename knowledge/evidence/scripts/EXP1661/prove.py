"""Match the early material layouts and preserve independently labeled bytes."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

O,N,previous,fast=map(Path,sys.argv[1:])
sys.path[:0]=[str(previous),str(fast)]
import coverage as c
from check_audit_merge import incremental

cases=[]
counts={}
for p in (O,N):
    rows=json.loads(p.read_text())
    group=Counter()
    for r in rows:
        group[f"parts:{r['c']}"]+=1
        for v in r['forms']:
            item,=v['results']
            group[f"shape:{r['c']}:{item['kind']}:{item['offset']}:{item['extra']}"]+=1
            group['shiftedClassMatches']+=len(item['shifted'])
            if r['c']<=3400:
                assert item['kind']=='uoPart'
                assert ((item['offset'],item['extra'])==(24,0))==(r['c']==3400)
                assert item['atTag']==item['at']+9+item['extra']
                assert all(x!=item['valueWord'] for x in item['shiftValueWords'])
                cases.append({**v,'file':r['hash'],'code':r['c'],'body':r['body'],'scopeCount':r['counts'],
                              'corpus':'Original' if p==O else 'Net'})
        if r['c']==629:
            assert p==O and not r['forms'] and len(r['unjoined'])==1
            v,=r['unjoined']
            assert v['widerGuardValue']==1000 and v['partAt']==v['modelAt']==[]
            earlier=dict(v,file=r['hash'],body=r['body'],scopeCount=r['counts'])
        elif r['c']<=3400:
            assert r['forms'] and not r['unjoined']
    counts['Original' if p==O else 'Net']=group

positive=[v for v in cases if v['corpus']=='Original']
assert len(positive)==3 and len(cases)==13
assert all(x['results'][0]['bodyPrefixDigest']==earlier['legacyMaterialPrefix'] for x in positive if x['code']<=1950)
cfg1500,= [v for v in positive if v['code']==1500]
cfg1950,= [v for v in positive if v['code']==1950]
assert cfg1500['results'][0]['allZeroTail'] and not cfg1500['body'] and cfg1500['scopeCount']==0
assert cfg1950['results'][0]['remaining']==38 and cfg1950['body'][0]['faces']==189
assert cfg1950['body'][0]['highest']==[7519] and cfg1950['results'][0]['payloadWord']==190

W=defaultdict(list)
for r in positive+[dict(file=earlier['file'],i=earlier['i'],material=earlier['density']-18,density=earlier['density'],
                         ds=earlier['ds'],results=[dict(at=earlier['ds']+20)])]:
    h=r['file'][:8];i=r['i'];m=r['material'];a=r['density'];p=r['ds'];q=r['results'][0]['at'];body=r['results'][0]
    assert (a-m,p-a)==(18,26)
    names=[(m,a,'earlyMaterial.classDeclaration'),(a,p,'earlyMaterial.densityParameterClassDeclaration'),
           (p,p+2,'earlyMaterial.nullNode'),(p+2,p+10,'earlyMaterial.nodeWordsUnknown'),
           (p+10,p+14,'earlyMaterial.inlineNodeId'),(p+14,q,'earlyMaterial.parameterFlagsUnknown'),
           (q,q+8,'earlyMaterial.densityParameterF64LE'),(q+8,q+9,'earlyMaterial.footerByteUnknown')]
    if 'atTag' in body:
        s=body['atTag']
        if q+9<s:names.append((q+9,s,'earlyMaterial.prePartWordBytesUnknown'))
        names.append((s,body['end'],'earlyMaterial.legacyPartClassDeclaration'))
        if r.get('code') in (1500,1950):
            names.append((body['end'],body['end']+body['remaining'],'earlyMaterial.legacyPartBodyUnknown'))
    W[h,i].extend(names)

F={}
for base,(_,_,_,_,streams) in c.read(186,'atlas').items():
    for i,(k,n,_) in enumerate(streams):
        if (base[:8],i) in W:F[base[:8],i]=(k,n)
M={(h,i):p for h,i,p in c.read(186,'ledger') if (h,i) in W}
for ex in c.ATLAS_DELTAS:
    for h,i,j,v in c.checked(ex,'delta'):
        if j is None and (h,i) in W:M[h,i]=incremental(M[h,i],v,F[h,i][1])
D=[]
tot=Counter();families=Counter();old=Counter()
for (h,i),w in sorted(W.items()):
    k,n=F[h,i]
    patch=[]
    for p,z,l in sorted(w):
        assert 0<=p<z<=n
        for a,b,prior,*_ in M[h,i]:
            if p>=b:continue
            if z<=a:break
            start=max(a,p);end=min(z,b)
            if prior!='outside':
                old[prior]+=end-start
                continue
            patch.append([start,end,l,1661,'outside'])
            tot[l]+=end-start
            families[k]+=end-start
    if patch:D.append([h,i,None,patch])
print(json.dumps(dict(corpusCounts=counts,sources=cases,oldest=earlier,byLabel=tot,byFamily=families,old=old,delta=D),
                 sort_keys=True,separators=(',',':')))
