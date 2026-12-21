from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
prior=p/'EXP1927'
b=lzma.decompress((prior/'residual.ndjson.xz').read_bytes())
c=json.loads((prior/'counts.json').read_bytes())
assert sha256(b).hexdigest()==c['residualSHA256']=='929abfa569d6e0e809d6fa89721fc6038cf41e81159d9fb20e5e233ec968a9b7'
[[h8,i,j,[[a,z,label,exp,previous]]]]=json.loads((here/'delta.json').read_bytes())
assert (h8,i,j,a,z,label,exp,previous)==('3c4752f1',0,0,63988,63996,'intersectionData.sampledSupport1Component0BE64',1929,'plain')
A=Counter()
N=0
frames=0
with out.open('x') as f:
    for h,s,t,span in map(json.loads,b.splitlines()):
        frames+=1
        ls=[]
        for x,y,kind,fmt in span:
            if (h[:8],s,t)==(h8,i,j) and x<z and a<y:
                assert x<=a<z<=y and (kind,fmt)==('INTERSECTION_DATA.values','f')
                if x<a:ls.append([x,a,kind,fmt])
                if z<y:ls.append([z,y,kind,fmt])
                N+=1
            else:ls.append([x,y,kind,fmt])
        assert ls==sorted(ls) and all(u[1]<=v[0] for u,v in zip(ls,ls[1:]))
        for x,y,kind,fmt in ls:A[kind+'|'+fmt]+=y-x
        f.write(json.dumps([h,s,t,ls],separators=(',',':'))+'\n')
assert frames==c['frameCount']==289 and N==1
assert sum(A.values())==c['remaining']-8==89782
assert A['INTERSECTION_DATA.values|f']==c['remainingByDeclaredField']['INTERSECTION_DATA.values|f']-8
result=dict(previous=c['remaining'],added=8,remaining=sum(A.values()),
            frameCount=frames,previousSHA256=c['residualSHA256'],residualSHA256=sha256(out.read_bytes()).hexdigest(),
            remainingByDeclaredField=A)
print(json.dumps(result,separators=(',',':'),sort_keys=True))
