"""Test named cap and side faces against the owning extrusion profile."""
from collections import Counter
import json
from math import hypot
import sys

def read(p): return json.load(open(p))
T=1e-9
N={(r[0],r[3]):r for r in read(sys.argv[1])['stars']}
R={(r[0],r[3]):r for r in read(sys.argv[2])['vertices']}
fit={(r[0],r[3]):r for r in read(sys.argv[3])['rows']}
cnt=Counter()
rows=[]
def near(a,b): return hypot(*(x-y for x,y in zip(a,b)))<=T
def equals(s,t): return len(s)==len(t) and all(sum(near(a,b) for b in t)==1 for a in s)
def unique(v):
    r=[]
    for a in v:
        if not any(near(a,b) for b in r):
            r.append(a)
    return r
for key,r in sorted(R.items()):
    if key not in N or key not in fit:
        continue
    n=N[key]
    match=fit[key]
    source=r[12]
    prof,ex=source
    assert prof[0]=='moProfileFeature_c' and ex[0]=='moExtrusion_c' and ex[2]==r[7]
    assert ex[8][0][2]==prof[1]
    assert prof[10]['planeFeature']==3
    cnt['readOwnership']+=1
    M=prof[10]['rotation']
    points=[tuple(M[k][0]*x+M[k][1]*y for k in (0,2)) for _,x,y in prof[10]['points']]
    lines=[(ident,i,j,p) for ident,i,j,p in prof[10]['lines'] if ident>0 and p in prof[10]['chain'][0]]
    P=unique(points[k] for _,i,j,_ in lines for k in (i,j))
    cnt['formWithP8']+=any(p==8 for _,_,_,p in lines)
    cnt['selector3InFormWithP8']+=any(p==8 for _,_,_,p in lines) and any(role=='short' and word==3 for role,word in match[7])
    out=[]
    for (role,word),target in zip(match[7],match[9]):
        native=[f for f in n[-1] if f[2]==target]
        assert len(native)==1
        face,_,_,support,v,origin=native[0]
        Q=unique((x,z) for x,y,z in v)
        if role=='short':
            source_lines=[(p,ident) for ident,i,j,p in lines if equals([points[i],points[j]],Q)]
            shifted=[(p,ident) for ident,i,j,p in lines if equals([points[i],points[j]],[(x+1e-6,z) for x,z in Q])]
            cnt['sidesCompared']+=1
            cnt['sidesExactSourceLine']+=len(source_lines)==1
            cnt['sidesShifted']+=bool(shifted)
            cnt[f'sideWord{word}PMatch']+=any(p==word for p,_ in source_lines)
            cnt[f'sideWord{word}Compared']+=1
            out.append([role,word,target,face,source_lines])
        else:
            good=equals(P,Q)
            cnt['capsCompared']+=1
            cnt['capsExactSourceLoopVertices']+=good
            cnt['capsShifted']+=equals(P,[(x+1e-6,z) for x,z in Q])
            cnt[f'capWord{word}AtSourceY0']+=abs(origin[1])<=T
            cnt[f'capWord{word}Compared']+=1
            out.append([role,word,target,face,good,abs(origin[1])<=T])
    rows.append([key[0],r[1],r[3],r[7],prof[2],out])
print(json.dumps(dict(counts=cnt,rows=rows),indent=2,sort_keys=True))
