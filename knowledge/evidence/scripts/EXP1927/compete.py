from pathlib import Path
from collections import Counter
import json,sys

src=Path(__file__).with_name('check.py')
s=src.read_text().split('\nframes=',1)[0]
s=s.replace("if ax==0:return 'exactly orthogonal',[]","if ax==0 and not control:return 'exactly orthogonal',[]")
exec(compile(s,str(src),'exec'))
target=next(t for t in json.load(open(sys.argv[1]))['targets'] if t[:4]==['3c4752f1',0,1,335])
expected=json.load(open(sys.argv[3]))
observed={ (r,c) for h,i,j,part,r,slot,role,c,sg,t,m,flag,k in expected['nonExcluded'] if [h,i,j,part,slot]==['3c4752f1',0,1,335,0] and flag=='strict' and c==2*slot+role}
assert observed=={(7,0),(9,0),(24,0),(24,1)}
f=next(x for x in json.load(sys.stdin) if (x['h'][:8],x['stream'],x['frame'])==('3c4752f1',0,1))
h,i,j,x,q,g,types,a,b,n,sd,ed,slots,cause=target
assert f['streamDigest']==sd and f['expandedDigest']==ed
p=next(r for r in f['C'] if r['index']==x)
d=next(r for r in f['data'] if r['index']==g)
assert p['chart']['index']==q and p['chart']['n']==n and d['values']['at']==a and d['values']['end']==b
sample=nums(raw(p['chart']['position']))
comp=nums(raw(d['values']))
assert p['chart']['parsedXYZMatches'] and len(sample)==3*n and len(comp)==4*n
out=[]
for row,col in sorted(observed):
    P=tuple(map(F,sample[3*row:3*row+3]))
    expected=cell(comp[4*row+col])
    same=[]; wrong=[]; tested=Counter()
    for slot,surf in enumerate(p['surfaces']):
        _,hyp=hypotheses(P,surf,True)
        assert hyp
        for k,sg,t,bounds,model,num,den in hyp:
            label='expected' if (slot,k)==(0,col) else 'competing'
            tested[label]+=1
            if overlaps(bounds,expected):
                if label=='expected':same.append([model,sg,t,inside(bounds,expected)])
                else:wrong.append([slot,k,model,sg,t,inside(bounds,expected)])
    out.append([row,col,a+32*row+8*col,dict(tested),sorted(same),sorted(wrong)])
print(json.dumps(out,separators=(',',':')))
