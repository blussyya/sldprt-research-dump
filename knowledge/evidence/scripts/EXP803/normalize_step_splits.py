"""EXP-803. Join STEP circle trims and cylinder patches at redundant seams."""
from collections import Counter
import math

T=1e-9
A=1e-10


def reverse(e):
    return [e[1],e[0],*e[2:]]


def join(a,b):
    if a[2]!=31 or b[2]!=31 or len(a)!=9 or len(b)!=9:
        return None
    if abs(a[3]-b[3])>T or math.dist(a[7],b[7])>T:
        return None
    if max(abs(abs(g[8][2])-1) for g in (a,b))>A:
        return None
    hits=[(x,y) for x in (a,reverse(a)) for y in (b,reverse(b))
          if math.dist(x[1],y[0])<=T]
    if len(hits)!=1:
        return None
    x,y=hits[0]
    def sign(e):
        p,q,c=e[0],e[6],e[7]
        v=(p[0]-c[0])*(q[1]-c[1])-(p[1]-c[1])*(q[0]-c[0])
        if abs(v)<=1e-18:
            raise ValueError('arc midpoint does not select a direction')
        return math.copysign(1,v)
    s=sign(x)
    if s!=sign(y):
        return None
    span=x[5]+y[5]
    if span>=2*math.pi-A:
        return None
    c=x[7]
    rad=x[3]
    theta0=math.atan2(x[0][1]-c[1],x[0][0]-c[0])
    def at(theta):
        return (c[0]+rad*math.cos(theta0+s*theta),c[1]+rad*math.sin(theta0+s*theta),c[2])
    assert max(math.dist(at(x[5]/2),x[6]),math.dist(at(x[5]),x[1]),
               math.dist(at(x[5]+y[5]/2),y[6]),math.dist(at(span),y[1]))<=T
    return [x[0],y[1],31,rad,None,span,at(span/2),c,x[8]]


def collapse(ring):
    r=list(ring)
    joined=0
    while len(r)>2:
        for k in range(len(r)):
            j=(k+1)%len(r)
            v=join(r[k],r[j])
            if v is not None:
                r=[v]+[r[i%len(r)] for i in range(k+2,k+len(r))]
                joined+=1
                break
        else:
            break
    return r,joined


def order(rows):
    cycle=[rows[0]]
    unused=rows[1:]
    while unused:
        p=cycle[-1][1]
        choices=[(i,g) for i,b in enumerate(unused) for g in (b,reverse(b))
                 if math.dist(g[0],p)<=T]
        if len(choices)!=1:
            return order_away(rows)
        i,e=choices[0]
        cycle.append(e)
        unused.pop(i)
    assert math.dist(cycle[-1][1],cycle[0][0])<=T
    return cycle


def order_away(rows):
    cycle=[reverse(rows[0])]
    unused=rows[1:]
    while unused:
        p=cycle[-1][1]
        (i,e),=[(j,g) for j,b in enumerate(unused) for g in (b,reverse(b))
               if math.dist(g[0],p)<=T]
        cycle.append(e)
        unused.pop(i)
    assert math.dist(cycle[-1][1],cycle[0][0])<=T
    return cycle


def normalize(faces):
    out=[]
    cylinders=[]
    stats=Counter(rawFaces=len(faces))
    for i,k,O,N,r,L in faces:
        if k==50 and len(L)==2 and abs(abs(N[2])-1)<=A:
            normalized=[collapse(g) for g in L]
            stats['capArcJoins']+=sum(j for _,j in normalized)
            out.append([i,k,O,N,r,[g for g,_ in normalized]])
        elif k==51:
            group=[q for q in cylinders if math.dist(q[0][2][:2],O[:2])<=T and abs(q[0][4]-r)<=T]
            if group:
                q,=group
                q.append([i,k,O,N,r,L])
            else:
                cylinders.append([[i,k,O,N,r,L]])
            assert abs(abs(N[2])-1)<=A
        else:
            out.append([i,k,O,N,r,L])
    for group in cylinders:
        by_edge={}
        for f in group:
            r,=f[5]
            assert len(r)==4
            for edge in r:
                by_edge.setdefault(edge[4],[]).append((f,edge))
        adj={f[0]:set() for f in group}
        for uses in by_edge.values():
            if len(uses)==1:
                continue
            (f,a),(g,b)=uses
            assert all(e[2]==30 and math.dist(e[0][:2],e[1][:2])<=T for e in (a,b))
            adj[f[0]].add(g[0])
            adj[g[0]].add(f[0])
        unseen=set(adj)
        while unseen:
            ids=set()
            walk=[min(unseen)]
            while walk:
                q=walk.pop()
                if q in ids:
                    continue
                ids.add(q)
                walk.extend(adj[q]-ids)
            unseen-=ids
            patch=[f for f in group if f[0] in ids]
            if len(patch)==1:
                out.append(patch[0])
                continue
            inside=[[e for f,e in uses if f[0] in ids] for uses in by_edge.values()]
            border=[uses[0] for uses in inside if len(uses)==1]
            seams=sum(len(uses)==2 for uses in inside)
            assert seams==len(ids)-1
            ring=order(border)
            merged,n=collapse(ring)
            assert n==2*seams and len(merged)==4
            out.append([*patch[0][:5],[merged]])
            stats['cylinderSeams']+=seams
            stats['splitCylinderSupports']+=1
            stats['sideArcJoins']+=n
    stats['normalizedFaces']=len(out)
    return out,stats
