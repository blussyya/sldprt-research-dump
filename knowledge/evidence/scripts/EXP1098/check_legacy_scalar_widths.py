"""Compare the old named scalar widths with textual dimensions and typed PMI values."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import struct
import sys

root,maps=map(Path,sys.argv[1:3])
scripts=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(scripts.resolve()/f'EXP{x}') for x in (183,195,203,458)]
from arrays import inputs
from feature_nodes import xml,candidates,features_tag
from parameters import NUMBER,keyword,headers,database
from named_scalars import generic

result=[]
totals=Counter()
offsets=(-4,-2,0,2,4,6,8,10,12,14)
for f in inputs(root,maps):
    code=f['version']
    if code>=10000:
        continue
    doc=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    mgr=next((s for s in f['streams'] if s['type']=='CMgrHdr2'),None)
    if not doc or not mgr:
        continue
    try:
        _,words=keyword(doc)
        name={(int(q.get('id')),q.get('Name')):q.get('Type') or q.tag
              for q in xml(doc) if (q.get('id')or'').isdecimal() and q.get('Name')}
        active,=[r[4]for r in headers(mgr['data'],3400 if code==3800 else code)[0] if r[3]]
    except (AssertionError,ValueError,KeyError,IndexError,struct.error):
        totals['documentError']+=1
        continue
    typed=defaultdict(set)
    cad=next((x for x in f['streams']if x['type']=='PMISemanticDataDB'),None)
    if cad:
        try:
            for q in database(cad,Counter())[0].values():
                if b'cadText'in q and len(q[b'dimItems'])==1:
                    v=q[b'dimItems'][0]
                    if math.isfinite(v[b'value']) and v[b'value']!=0:
                        typed[q[b'cadText'].decode()].add((v[b'dimSubType'].decode(),v[b'value']))
        except (AssertionError,ValueError,KeyError,IndexError,struct.error,UnicodeError):
            totals['pmiError']+=1
    X={}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures' or f"Config-{active}-" not in s['name']:
            continue
        b=s['data']
        try:
            tag=features_tag(b)
            F=sorted((off,fid,n,name[fid,n])for off,_,fid,n in candidates(b,tag) if (fid,n)in name)
            N=list(generic(b,tag,code))
        except (AssertionError,ValueError,KeyError,IndexError,struct.error):
            totals['featureError']+=1
            continue
        Fs=[r[0]for r in F]
        for a,after,at,n,kind in N:
            j=bisect_right(Fs,a)-1
            if j<0 or kind!='D':
                continue
            label=n+'@'+F[j][2]
            textual=sorted(words[label])
            W=typed.get(label,[])
            if len(textual)!=1 and len(W)!=1:
                continue
            textualFit,typedFit=[],[]
            W=list(W)
            for step in offsets:
                if at+step<after+12 or at+step+8>len(b):
                    continue
                d=struct.unpack_from('<d',b,at+step)[0]
                n=struct.unpack_from('<I',b,at+step)[0]
                if not math.isfinite(d):continue
                if len(textual)==1:
                    mark,x,deg=NUMBER.fullmatch(textual[0]).groups()
                    x=x.replace(',','.');value=float(x)
                    bar=0.5*10**(-len(x.partition('.')[2]))+1e-10
                    scales=(math.pi/180,) if deg else (.001,.0254,.01,1.)
                    if value!=0 and any(abs(d-value*k)<=max(5e-13,abs(value*k)*1e-12) for k in scales):
                        textualFit.append(step)
                if len(W)==1:
                    sub,y=W[0]
                    if d==y or not sub and n==y:
                        typedFit.append(step)
            if textualFit or typedFit:
                result.append(dict(file=f['sha'],stream=s['id'],offset=at,code=code,feature=F[j][1],type=F[j][3],
                                   dimensionLabel=name and label.split('@')[0],text=textualFit,pmi=typedFit,
                                   zero6=b[after+12:after+18]==bytes(6)))
            totals['compared']+=1
print(json.dumps(dict(totals=totals,rows=result),sort_keys=True,indent=1))
