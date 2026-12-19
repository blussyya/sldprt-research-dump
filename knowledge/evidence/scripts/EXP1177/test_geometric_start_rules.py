"""Compare independent geometric start choices with the saved strip's sector."""
import json,math,re,struct,sys
from collections import Counter,defaultdict
from pathlib import Path
S=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(S/f'EXP{x}')for x in (183,949)]
from arrays import inputs
from read_reference_plane_box import TAG,check,TOL

TAU=math.tau
E=[(1,0,0),(0,1,0),(0,0,1)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):
    x,y,z=a;p,q,r=b
    return y*r-z*q,z*p-x*r,x*q-y*p
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,b):return tuple(x*b for x in a)

def main(root,maps,geometry,chart,starts):
    S={(r['file'],r['stream'],r['at']):r for r in json.loads(geometry.read_text())['rows']}
    H={(r['file'],r['stream'],r['at']):r['matches'][0]['privateRingChart'] for r in json.loads(chart.read_text())['report']if len(r['matches'])==1}
    W=defaultdict(list);seen=set()
    for r in json.loads(starts.read_text())['out']:
        k=r['file'],r['displayIndex']
        if k in seen:continue
        seen.add(k);W[r['file']].append(r)
    counts=defaultdict(Counter); C=[]
    sameGeometry=defaultdict(list); sameOrientation=defaultdict(list)
    for f in inputs(root,maps):
        h=f['sha'][:8]
        if not (rows:=W.pop(h,[])):continue
        T={s['id']:s for s in f['streams']}
        boxes={}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data'];arr=[]
            for m in re.finditer(re.escape(TAG),b):
                a=m.end();r=check(b,a)
                if r and r[0]>0 and max(r[1:3])<=TOL:arr.append(struct.unpack_from('<3d',b,a+25))
            if len(arr)==1:boxes[s['name']]=arr[0]
        for r in rows:
            i,n=r['stream'],r['n'];k=h,i,r['at'];a=S[k];p=H[k]
            O,N,X=tuple(a['center']),tuple(a['normal']),tuple(p['inner'][0]['x']);Y=cross(N,X)
            true=round(r['startRadians']['innerX']*n/TAU)%n
            R=a['inner'];V=[add(O,scale(add(scale(X,math.cos(TAU*j/n)),scale(Y,math.sin(TAU*j/n))),R))for j in range(n)]
            specs={}
            for name,v in [('planeX',p['planeX']),('originToward',scale(O,-1)),('originAway',O)]:
                specs[name]=v
            cfg=T[i]['name'].removesuffix('-ResolvedFeatures')
            if cfg in boxes:
                d=sub(boxes[cfg],O)
                specs.update(boxCentreToward=d,boxCentreAway=scale(d,-1))
            for j,e in enumerate(E):
                specs['positiveAxis'+str(j)]=e
                specs['negativeAxis'+str(j)]=scale(e,-1)
            def project(v):
                x,y=dot(v,X),dot(v,Y)
                if math.hypot(x,y)<=1e-9:return None
                return math.atan2(y,x)*n/TAU
            proposals={'nativeStart':0,'nativeHalfTurn':n//2}
            for name,v in specs.items():
                q=project(v)
                if q is None:continue
                for mode,choose in [('nearest',round),('floor',math.floor),('ceil',math.ceil)]:
                    proposals[name+':'+mode]=choose(q)%n
            for j in range(3):
                k=tuple((j+w)%3 for w in range(3))
                proposals['lexMin'+str(j)]=min(range(n),key=lambda i:tuple(V[i][u]for u in k))
                proposals['lexMax'+str(j)]=max(range(n),key=lambda i:tuple(V[i][u]for u in k))
            for name,q in proposals.items():
                counts[name]['checked']+=1
                counts[name]['matched']+=q==true
            C.append(dict(file=h,code=r['code'],index=r['displayIndex'],owner=r['owner'],slot=r['slot'],
                          count=n,observedStart=true,proposals=proposals))
            shape=(O,N,X,tuple(p['outer'][0]['x']),a['inner'],a['outer'],n)
            sameGeometry[shape].append((h,r['displayIndex'],r['code'],r['owner'],r['slot'],true))
            orient=(h,r['code'],r['stream'],r['owner'],N,X,tuple(p['outer'][0]['x']),a['inner'],a['outer'],n)
            sameOrientation[orient].append((h,r['displayIndex'],r['code'],r['owner'],r['slot'],true))
    assert not W
    print(json.dumps(dict(counts=counts,rows=C,exactShapeTwins=[r for r in sameGeometry.values()if len(r)>1],
                          orientationConflicts=[R for R in sameOrientation.values()if len({r[-1]for r in R})>1]),
                     sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
