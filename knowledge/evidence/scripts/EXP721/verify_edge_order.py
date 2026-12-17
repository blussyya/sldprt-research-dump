from collections import Counter
import json
import math
import sys

T = 1e-9

def near(a,b):
    return math.hypot(*(x-y for x,y in zip(a,b))) <= T

def unique(rows):
    out=[]
    for r in rows:
        if not any(near(r,q) for q in out):
            out.append(r)
    return out

def eq(a,b):
    return len(a)==len(b) and all(sum(near(x,y) for y in b)==1 for x in a)

def load(p):
    return json.load(open(p))

def compare_edge(c,d,owner,stars):
    pro,ex = parents[d,c,owner]
    assert ex[8][0][2] == pro[1] and ex[2] == owner
    sketch=pro[10]
    assert sketch['planeFeature']==3
    M=sketch['rotation']
    t=sketch.get('offset') or [0,0,0]
    pp=[tuple(M[k][0]*x+M[k][1]*y+t[k] for k in (0,2)) for _,x,y in sketch['points']]
    parentsByP=[(p,u,v) for ident,u,v,p in sketch['lines'] if ident>0 and p in sketch['chain'][0]]
    profile=unique(pp[k] for _,u,v in parentsByP for k in (u,v))
    byID={}
    for part in stars:
        for fid,o,normal,points in part:
            xy=unique((x,z) for x,y,z in points)
            if abs(abs(normal[1])-1)<=T:
                if not eq(xy,profile):
                    continue
                byID[fid]=(True,int(abs(o[1]-t[1])>T))
            else:
                ids=[p for p,u,v in parentsByP if eq([pp[u],pp[v]],xy)]
                if len(ids)!=1:
                    continue
                byID[fid]=(False,ids[0])
    return set(byID.values()),byID

parents={(r[0],r[1],r[12][1][2]):r[12] for r in load(sys.argv[2])['vertices']}
C, results=Counter(), []
for d,i,c,start,end,pose,n,rows,joined,tail in load(sys.argv[1])['rows']:
    encoded=[]
    for a,z,word,typed in rows:
        size=[x[1] for x in typed]
        names={(t[1]==24,t[4]) for t in typed}
        source={tuple(t[2:4]) for t in typed}
        assert len(source)==1 and len(names)==4
        encoded.append((a,z,word,size,names,source.pop()[0]))
    comparisons=[]
    for phase,state,face,body,matches in joined:
        order=[]
        for row in encoded:
            a,z,word,size,names,owner=row
            options=[]
            for k,(storedEdge,nativeEdge,nativeId,faces,stars) in enumerate(matches):
                express,byID=compare_edge(c,d,owner,stars)
                if express==names:
                    options.append([k,storedEdge,nativeEdge,nativeId,faces])
            order.append((a,z,word,size,sorted(names),owner,options))
        match=all(len(x[-1])==1 for x in order)
        one_each=match and len({x[-1][0][1] for x in order})==4
        C['stateCompared'] += 1
        C['allFourUnique'] += one_each
        C['allFourRowsNamed'] += sum(len(x[-1])==1 for x in order)
        if one_each:
            seq=[x[-1][0][0] for x in order]
            plus = all(seq[k]==(seq[0]+k)%4 for k in range(4))
            minus = all(seq[k]==(seq[0]-k)%4 for k in range(4))
            C['followsFINOrder'] += plus
            C['reverseFINOrder'] += minus
            C['exactFINStart'] += seq[0]==0
            C['rawZeroWords'] += sum(x[2]==0 for x in order)
        else:
            seq,plus,minus = None,False,False
        comparisons.append([phase,state,face,body,order,seq,plus,minus])
    C['scopesCompared'] += 1
    results.append([d,i,c,start,end,pose,n,comparisons,tail])
print(json.dumps(dict(counts=C,rows=sorted(results)),indent=2,sort_keys=True))
