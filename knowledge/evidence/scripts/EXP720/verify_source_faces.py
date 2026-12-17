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

lines = {(r[0][:8],r[1],r[2],r[6]):r for r in load(sys.argv[1])['rows']}
parents = {(r[0],r[1],r[12][1][2]):r[12] for r in load(sys.argv[3])['vertices']}
C,rows=Counter(),[]
for d,i,c,at,end,plane,raw,slot,exact,partial,projected,native in load(sys.argv[2])['rows']:
    if len(native)!=1:
        C['notOneEarlierEdge'] += 1
        continue
    a = lines[d,i,c,at]
    n = a[13]
    shared = {tuple(q[2:4]) for q in n}
    assert len(shared)==1
    owner,second=shared.pop()
    pro,ex = parents[d,c,owner]
    assert ex[8][0][2] == pro[1] and ex[2] == owner
    sketch=pro[10]
    assert sketch['planeFeature']==3
    M=sketch['rotation']
    t=sketch.get('offset') or [0,0,0]
    pp=[tuple(M[k][0]*x+M[k][1]*y+t[k] for k in (0,2)) for _,x,y in sketch['points']]
    parentsByP=[(p,u,v) for ident,u,v,p in sketch['lines'] if ident>0 and p in sketch['chain'][0]]
    profile=unique(pp[k] for _,u,v in parentsByP for k in (u,v))
    saved={(width==24,ordinal) for _,width,_,_,ordinal,_ in n}
    phase,state,index,nid,body,joinedFaces,stars=native[0]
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
    C['fourNamedFaces'] += len(byID)==4
    C['actualFacesInNaming'] += all(f in byID for f in joinedFaces)
    want=set(byID.values())
    C['sourceFaceSetMatches'] += want==saved and len(want)==4
    C['swappedRoleSetMatches'] += {(not x,y) for x,y in saved}==want
    C['sourceP8'] += (False,8) in saved
    if (False,8) in saved:
        C['replaceP8ByP3Matches'] += (saved-{(False,8)}|{(False,3)})==want
    common=set.intersection(*[{f[0] for f in n} for n in stars])
    C['exactTwoSharedFaces'] += set(joinedFaces)==common and len(common)==2
    C['commonNamePair'] += len(common)==2 and len({byID[x] for x in common if x in byID})==2
    rows.append([d,i,c,at,end,plane,owner,phase,state,index,nid,body,joinedFaces,
                 [list(q) for q in sorted(saved)],[[*v,k] for k,v in sorted(byID.items())],
                 [sorted(f[0] for f in q) for q in stars],a[14],want==saved])
print(json.dumps(dict(counts=C,rows=sorted(rows)),indent=2,sort_keys=True))
