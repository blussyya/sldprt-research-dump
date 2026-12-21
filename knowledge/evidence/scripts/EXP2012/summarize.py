from collections import Counter,defaultdict
from pathlib import Path
import json,sys

a,b,c,d,netsk=map(Path,sys.argv[1:])
def read(p):return json.loads(p.read_bytes())
def summarize(rows):
    models=[]
    for j in range(8):
        C=Counter();D=Counter();F=Counter()
        for r in rows:
            if r["footer"]!=1:continue
            t=r["tests"][j]
            for k,v in t.items():
                if isinstance(v,int):C[k]+=bool(v)
            D.update(t["footerExactShapes"])
            F.update(t["bodyStampExactShapes"])
        models.append(dict(counts=C,footerTriples=D,bodyTriples=F))
    return dict(records=len(rows),sourceFiles=len({r["h"]for r in rows}),saveCodes=sorted({r["c"]for r in rows}),
      scopes=sorted([*k,v]for k,v in Counter((r["bodies"],r["footer"])for r in rows).items()),models=models)
O=summarize(read(a));N=summarize(read(b))
assert O["records"]==983 and O["sourceFiles"]==10 and O["scopes"]==[[1,1,983]]
assert N["records"]==169 and N["sourceFiles"]==40 and N["scopes"]==[[1,1,169]]
assert O["models"][2]["counts"]["bodyStampType77First"]==830
assert O["models"][2]["counts"]["firstType77PositiveOnFooter"]==10
assert all(not x["footerTriples"] and not x["bodyTriples"]for z in (O,N)for x in z["models"])
X=Counter();Y=Counter()
for r in read(c):
    for gap,seen,hits in r["neighbors"]:
        X[gap]+=seen>0;Y[gap]+=hits>0
assert X[1]==X[-1]==944 and Y[1]==166 and Y[-1]==119
raw=defaultdict(list)
for r in read(d):
    for dv,nv,pv,v in r["rows"]:
        raw[r["h"],r["i"],r["cfg"]].append([r["v"],v,dv])
numbers=[]
for k,rows in sorted(raw.items()):
    D=defaultdict(set);R=defaultdict(set);dv=Counter()
    for a,b,c in rows:
        D[a].add(b);R[b].add(a);dv[c]+=1
    numbers.append([*k,len(rows),len(dv),max(dv.values()),
                    sum(len(x)>1 for x in D.values()),sum(len(x)>1 for x in R.values())])
print(json.dumps(dict(original=O,net=N,netFraming=read(netsk)["counts"],neighbors=dict(checked=X,firstWordMatches=Y),
                      offsets=numbers),sort_keys=True,separators=(",",":")))
