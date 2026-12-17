from collections import Counter
import json,math,sys

T=1e-9

def near(a,b):
    return math.hypot(*(x-y for x,y in zip(a,b)))<=T

def unique(a):
    out=[]
    for z in a:
        if not any(near(z,w) for w in out):
            out.append(z)
    return out

def eq(a,b):
    return len(a)==len(b) and all(sum(near(x,y) for y in b)==1 for x in a)

def read(path):
    return json.load(open(path))

parents={(r[0],r[1],r[12][1][2]):r[12] for r in read(sys.argv[2])['vertices']}
C=Counter();out=[]
traces=read(sys.argv[3])['edgeEnds']
hidden={r[1]:r for r in traces if r[0]=='hiddenTypedPlaneSupport'}
for d,i,c,_,_,states in read(sys.argv[1])['rows']:
    if d not in hidden:
        continue
    trace=hidden[d]
    names=trace[12]
    at=trace[4]
    assert trace[2]==c
    owners={r[3] for r in names}
    assert len(owners)==1
    owner=owners.pop()
    wanted={(r[2]=='@shortChooserFirst',r[5]) for r in names}
    profile,ex=parents[d,c,owner]
    assert ex[8][0][2]==profile[1] and ex[2]==owner
    sk=profile[10]
    assert sk['planeFeature']==3
    M=sk['rotation']; t=sk.get('offset') or [0,0,0]
    coords=[tuple(M[k][0]*x+M[k][1]*y+t[k] for k in (0,2)) for _,x,y in sk['points']]
    region=[(p,u,v) for ident,u,v,p in sk['lines'] if ident>0 and p in sk['chain'][0]]
    footprint=unique(coords[w] for p,u,v in region for w in (u,v))
    hits=[];nearest=[]
    for phase,state,support,body,F in states:
        roles={}
        nativeIds={};normals={};origins={}
        for index,nid,N,O,points,nbrs in F:
            nativeIds[index]=nid;normals[nid]=N;origins[nid]=O
            xz=unique((x,z) for x,y,z in points)
            if abs(abs(N[1])-1)<=T:
                if eq(xz,footprint):
                    roles[index]=(True,int(abs(O[1]-t[1])>T))
            else:
                side=[p for p,u,v in region if eq(xz,[coords[u],coords[v]])]
                if len(side)==1:
                    roles[index]=(False,side[0])
        for index,nid,N,O,points,nbrs in F:
            graph={index,*nbrs}
            if len(graph)!=5 or not graph<=roles.keys():
                continue
            actual={roles[x] for x in graph}
            C['completeStars']+=1
            C['roleSwapControl']+={(not x,n) for x,n in wanted}==actual
            shifted = {(x,n if x else n+1) for x,n in wanted} == actual
            C['shiftedPControl'] += shifted
            C['shiftedPMatchesIndependentSupport'] += shifted and nid == support
            d0=len(wanted.symmetric_difference(actual))
            nearest.append((d0,nid,sorted(actual-wanted),sorted(wanted-actual)))
            if wanted==actual:
                dot=sum(a*b for a,b in zip(N,normals[support]))
                sep=abs(sum(n*(x-y) for n,x,y in zip(N,O,origins[support])))
                C['opposedAndSeparated']+=dot<=-1+1e-12 and sep>1e-9
                C['parallelAndSeparated']+=abs(dot)>=1-1e-12 and sep>1e-9
                hits.append([phase,state,body,nid,support,nid==support,sorted(nativeIds[k] for k in nbrs),
                            [[nativeIds[k],*roles[k]] for k in sorted(graph)],dot,sep])
    C['exactOneScopeSide']+=len(hits)==1
    C['scopeIsSameAsSketchSupport']+=any(entry[5] for entry in hits)
    C['allocations_'+str(trace[9]-trace[8])]+=1
    C['checkedReference']+=1
    out.append([d,i,c,at,owner,sorted(wanted),hits,sorted(nearest)[:2] if not hits else []])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
