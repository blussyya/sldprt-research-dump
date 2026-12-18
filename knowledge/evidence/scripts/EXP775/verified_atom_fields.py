from collections import Counter
import json,sys

EXPECTED={'moCompSolidBody_c':1,'moCompWireBody_c':2,'moCompSurfaceBody_c':3}

files=[]
rows=[]
fields=[]
for name,path in zip(('original','earlier','net'),sys.argv[1:]):
    collected=set()
    x=json.load(open(path))
    for d,i,code,states,scopes in x['rows']:
        collected.add(d)
        for at,tagEnd,a,z,kind,t,n,x0,x1,atom0,atom1,matches in scopes:
            get=lambda j:[(phase,step,r[j][0]) for r in matches for phase,step in (r[:2],)
                          if len(r[j])==1 and r[j][0][1]==EXPECTED[kind]]
            verified=[]
            for j,(atomId,known) in enumerate(((x0,atom0),(x1,atom1))):
                typed=get(j+2)
                if known is not None and typed:
                    verified.append(j)
                    if name=='original':
                        fields.append([d,i,a+7+4*j,a+11+4*j,j])
            rows.append([name,d,i,code,at,kind,x0,x1,verified,[[p,k,v[0],v[-1]] for p,k,v in get(2)]])
    files.append(collected)
assert all(not f.intersection(g) for i,f in enumerate(files) for g in files[i+1:])
assert len(fields)==250
print(json.dumps(dict(fields=fields,rows=rows,distinctParts=list(map(len,files))),indent=2,sort_keys=True))
