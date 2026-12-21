from collections import Counter,defaultdict
import json,lzma,sys

groups=defaultdict(Counter)
residual={}
for line in lzma.open(sys.argv[1],'rt'):
    h,s,f,spans=json.loads(line)
    residual[h,s,f]=set(q for a,b,k,_ in spans if k=='INTERSECTION_DATA.values' for q in range(a,b))
q=json.load(sys.stdin)
for frame in q:
    k=frame['h'],frame['stream'],frame['frame']
    for c in frame.get('curves',[]):
        offset,end,_=c['data']
        R=residual[k]
        for col in range(4 if c['kind']==4 else 2):
            n=sum(all(j in R for j in range(p,p+8)) for p in range(offset+8*col,end,32 if c['kind']==4 else 16))
            if n:
                role=c['carriers'][col//2] if c['kind']==4 else {'type':'unassigned-two-word','child':None}
                groups[(c['kind'],col,role['type'],role['child'][1] if role['child'] else None)]['words']+=n
                groups[(c['kind'],col,role['type'],role['child'][1] if role['child'] else None)]['records']+=1
print(json.dumps(sorted([[*k,dict(v)] for k,v in groups.items()],key=lambda x:-x[-1]['words']),separators=(',',':')))
