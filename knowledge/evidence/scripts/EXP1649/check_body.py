"""Check an explicit bounded rectangular native solid with separate circular bores."""
from collections import defaultdict, Counter
from fractions import Fraction as F
from itertools import combinations, product
import json
import sys

p=json.load(sys.stdin)
M={k:dict(v)for k,v in p['data'].items()}
B,R,S,faces,loops,fins,edges,verts=(M[k]for k in ('BODY','REGION','SHELL','FACE','LOOP','FIN','EDGE','VERTEX'))
def v(a):return tuple(map(F,a))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def zero(a):return not any(a)
def sign(x):return (x>0)-(x<0)
def sense(x):return {'+':1,'-':-1}[x]
def fraction(x):return [x.numerator,x.denominator]
def power_bounds(x):
    if not x:return None
    x=abs(x);k=x.numerator.bit_length()-x.denominator.bit_length()
    while F(2)**k>x:k-=1
    while F(2)**(k+1)<=x:k+=1
    return [k,k+1]
def require(q,name,**info):
    if not q:raise ValueError(name,info)
def walk(table,start,nextkey,previous=None,cyclic=False):
    a=[];node=start;seen=set();prev=None
    while node and node not in seen:
        require(node in table,'typed chain pointer missing',node=node)
        x=table[node]
        if previous and (a or not cyclic):
            require(x[previous]==(prev or 0),'chain inverse pointer mismatch',node=node)
        seen.add(node);a.append(node);prev=node;node=x[nextkey]
    if cyclic:
        require(a and node==start and (not previous or table[start][previous]==prev),'cycle not closed',start=start)
    else:require(not node,'unexpected chain cycle',start=start)
    return a
def literal_axis(x):
    n=v(x);q=[i for i,t in enumerate(n)if t]
    require(len(q)==1 and abs(n[q[0]])==1,'noncoordinate literal unit axis')
    return q[0],sign(n[q[0]])
def ortho(n,x):
    a,b=v(n),v(x)
    return dot(a,a)==dot(b,b)==1 and dot(a,b)==0
def qpoint(i):
    require(i in verts and verts[i]['owner']==body,'foreign native vertex',vertex=i)
    return v(M['POINT'][verts[i]['point']]['pvec'])

def verify():
    global body
    require(len(p['scope'])==1 and not p['optional'] and len(B)==1 and len(p['body'])==1,'selected primary body inventory refused')
    body=next(iter(B));b=B[body];meta=p['body'][0]
    require(meta['ptr']==body and meta['type']=='solid' and meta['member']==1 and not meta['ambiguousMember'],'selected BODY not explicit sole solid')
    regions=walk(R,b['region'],'next','previous')
    require(set(regions)==set(R) and len(regions)==2 and {R[x]['type'] for x in regions}=={'V','S'}
            and all(R[x]['body']==body for x in regions),'solid/void REGION inventory refused')
    solid,void=(next(x for x in regions if R[x]['type']==k)for k in ('S','V'))
    carry,back=(R[x]['shell']for x in (solid,void))
    require({carry,back}==set(S) and S[carry]['body']==body and not S[back]['body']
            and all(S[x]['region']==y and not S[x]['next']for x,y in ((carry,solid),(back,void)))
            and not S[carry]['front_face'] and not S[back]['face'],'solid/void SHELL ownership refused')
    sf=walk(faces,S[carry]['face'],'next','previous')
    vf=walk(faces,S[back]['front_face'],'next_front','previous_front')
    require(set(sf)==set(vf)==set(faces) and all(faces[x]['shell']==carry and faces[x]['front_shell']==back for x in sf),
            'distinct regular/void face membership')
    require(len(M['PLANE'])==6 and len(M['CYLINDER'])==4 and len(faces)==10,'not six planes and four cylinder supports',
            rawPlanes=len(M['PLANE']),rawCylinders=len(M['CYLINDER']),rawFaces=len(faces))

    actualLines={i:e for i,e in edges.items()if e['curve']in M['LINE']}
    actualRings={i:e for i,e in edges.items()if e['curve']in M['CIRCLE']}
    require(len(actualLines)==len(M['LINE'])==12 and len(actualRings)==len(M['CIRCLE'])==8 and len(edges)==20,
            'not exact direct LINE/CIRCLE inventory')
    perFace={};seenLoop=set();seenFin=set();uses=defaultdict(list)
    for fid in sf:
        perFace[fid]=[]
        for lid in walk(loops,faces[fid]['loop'],'next'):
            require(lid not in seenLoop and loops[lid]['face']==fid,'wrong raw LOOP ownership',loop=lid)
            seenLoop.add(lid)
            cycle=walk(fins,loops[lid]['fin'],'forward','backward',cyclic=True)
            require(not seenFin.intersection(cycle),'FIN occurs in two loops',loop=lid)
            seenFin.update(cycle);perFace[fid].append(cycle)
            for prev,j in zip(cycle[-1:]+cycle[:-1],cycle):
                f=fins[j];e=edges[f['edge']];op=fins[f['other']]
                require(f['loop']==lid and e['owner']==body and op['other']==j and op['edge']==f['edge']
                         and sense(f['sense'])*sense(op['sense'])==-1 and e['fin']==(j if f['sense']=='+' else f['other'])
                         and not f['curve']and not op['curve'],'invalid typed reciprocal FIN',fin=j)
                require(fins[prev]['vertex']==op['vertex'],'loop native endpoints do not join',fin=j)
                uses[f['edge']].append((fid,j))
    require(seenLoop==set(loops) and seenFin==set(fins) and set(uses)==set(edges) and all(len(L)==2 and L[0][0]!=L[1][0] for L in uses.values()),
            'incomplete unique incidence')
    G=defaultdict(set)
    for (a,_),(b0,_) in uses.values():G[a].add(b0);G[b0].add(a)
    seen={sf[0]}
    while True:
        nxt=seen.union(*(G[i]for i in seen))
        if nxt==seen:break
        seen=nxt
    require(seen==set(sf),'disconnected face incidence')

    coords={i:qpoint(i)for i in verts}
    require(len(coords)==len(set(coords.values()))==8,'not eight native box vertices')
    levels=[sorted({a[i] for a in coords.values()})for i in range(3)]
    require(all(len(a)==2 for a in levels) and set(product(*levels))==set(coords.values()),'not exact Cartesian corners')
    info={};planeSides={};capAxis=None;cyl=[]
    for fid in sf:
        f=faces[fid];s=f['surface']
        if s in M['CYLINDER']:
            g=M['CYLINDER'][s]
            k,axisSign=literal_axis(g['axis'])
            require(ortho(g['axis'],g['x_axis']) and sense(f['sense'])*sense(g['sense'])==-1 and F(g['radius'])>0,
                    'literal bore frame/material side refused',face=fid)
            if capAxis is None:capAxis=k
            require(k==capAxis,'bores have different axial directions',face=fid)
            cyl.append(fid)
            continue
        require(s in M['PLANE'],'foreign face surface',face=fid)
        g=M['PLANE'][s];k,axisSign=literal_axis(g['normal'])
        require(ortho(g['normal'],g['x_axis']),'plane frame refused',face=fid)
        x=v(g['pvec'])[k]
        require(x in levels[k],'literal face plane misses Cartesian side',face=fid)
        side=levels[k].index(x)
        normalSign=axisSign*sense(f['sense'])*sense(g['sense'])
        require(normalSign==2*side-1 and (k,side) not in planeSides,'plane normal not outward or duplicate side',face=fid)
        planeSides[k,side]=fid;info[fid]=[k,side,normalSign]
    require(set(planeSides)==set(product(range(3),range(2))) and len(cyl)==4,'incomplete six-sided literal box')

    for eid,e in actualLines.items():
        c=M['LINE'][e['curve']];origin,d=v(c['pvec']),v(c['direction'])
        positive=e['fin'];negative=fins[positive]['other'];a,b0=(coords[fins[j]['vertex']]for j in (negative,positive))
        different=[i for i in range(3)if a[i]!=b0[i]]
        require(len(different)==1 and not zero(d) and zero(cross(sub(a,origin),d)) and zero(cross(sub(b0,origin),d))
                and sign(dot(sub(b0,a),d))==sense(c['sense']),'literal box EDGE endpoint or direction refusal',edge=eid)
        sides={(i,levels[i].index(a[i]))for i in range(3)if i not in different}
        require({planeSides[s]for s in sides}=={f for f,j in uses[eid]},'line between wrong box sides',edge=eid)
    capFaces=[planeSides[capAxis,s]for s in range(2)];planeProof=[]
    for fid,(k,side,normalSign)in sorted(info.items()):
        f=faces[fid];L=perFace[fid]
        exterior=[row for row in L if len(row)==4 and all(fins[j]['edge']in actualLines for j in row)]
        require(len(exterior)==1,'not one planar outer quadrilateral',face=fid)
        [ordered]=exterior;ids=[fins[j]['vertex']for j in ordered]
        require(len(set(ids))==4 and set(ids)=={i for i,c in coords.items()if c[k]==levels[k][side]},
                'wrong rectangular face corners',face=fid)
        axes=[(k+1)%3,(k+2)%3];area=sum(coords[a][axes[0]]*coords[b0][axes[1]]-coords[b0][axes[0]]*coords[a][axes[1]]
                                      for a,b0 in zip(ids,ids[1:]+ids[:1]))
        require(sign(area)==normalSign,'box face winding refused',face=fid)
        require(len(L)==(5 if fid in capFaces else 1),'wrong cap/side loop inventory',face=fid)
        require(all(len(row)==1 and fins[row[0]]['edge']in actualRings for row in L if row is not ordered),
                'non-ring inner cap loop',face=fid)
        planeProof.append(dict(face=fid,axis=k,side=side,outerFins=ordered,outwardSign=normalSign))
    capSet=set(capFaces);otherAxes=[i for i in range(3)if i!=capAxis];bore=[];ringSeen=set();radiusRefusals=[]
    for fid in cyl:
        f=faces[fid];s=f['surface'];g=M['CYLINDER'][s];center=v(g['pvec']);r=F(g['radius'])
        rows=perFace[fid]
        require(len(rows)==2 and all(len(a)==1 for a in rows),'not two direct vertexless bore rings',face=fid)
        measured={};outerEnvelope=r
        for [j] in rows:
            fin=fins[j];eid=fin['edge'];e=actualRings[eid];k=M['CIRCLE'][e['curve']]
            require(eid not in ringSeen and not fin['vertex'] and not fins[fin['other']]['vertex'],'repeated or finite bore ring',edge=eid)
            ringSeen.add(eid)
            c=v(k['centre']);ax,axisSign=literal_axis(k['normal'])
            r0=F(k['radius'])
            require(ortho(k['normal'],k['x_axis']) and ax==capAxis and r0>0
                    and all(c[i]==center[i]for i in otherAxes),'literal bore frame or axis mismatch',edge=eid,
                    centreExact=[c[i]==center[i]for i in otherAxes])
            outerEnvelope=max(outerEnvelope,r0)
            if r0!=r:
                radiusRefusals.append(dict(edge=eid,cylinderFace=fid,ringMinusCylinderExactMetres=fraction(r0-r),
                                           absGapPow2Metres=power_bounds(r0-r)))
            require(c[capAxis]in levels[capAxis],'ring not on literal cap plane',edge=eid)
            side=levels[capAxis].index(c[capAxis]);pairs=uses[eid]
            require(side not in measured and {a for a,_ in pairs}=={fid,capFaces[side]},'ring attached to wrong cap',edge=eid)
            winding=axisSign*sense(k['sense'])*sense(fin['sense'])
            require(winding==2*side-1,'inward cylinder boundary winding refused',edge=eid)
            other=next(k0 for a,k0 in pairs if a==capFaces[side])
            require(winding==-axisSign*sense(k['sense'])*sense(fins[other]['sense']) and -winding==-(2*side-1),
                    'cap hole winding not opposite exterior',edge=eid)
            measured[side]=dict(edge=eid,capFace=capFaces[side],positiveAxisWinding=winding,pairedFins=[j,other])
        require(set(measured)=={0,1},'both literal cap rings not established',face=fid)
        for i in otherAxes:
            m,Mx=levels[i]
            require(m+outerEnvelope<center[i]<Mx-outerEnvelope,'bore not strictly inside rectangle',face=fid,axis=i)
        bore.append((fid,center,r,outerEnvelope,measured))
    require(ringSeen==set(actualRings),'unaccounted circle EDGE')
    clearance=[]
    for (f,P,r,rmax,_),(g,Q,s,smax,_) in combinations(bore,2):
        dd=sum((P[i]-Q[i])**2 for i in otherAxes);rr=(rmax+smax)**2
        require(dd>rr,'closed bore disks touch or overlap',faces=[f,g])
        clearance.append([f,g,fraction(dd-rr)])
    vertexProof=[]
    for vid in verts:
        meet={f['edge']for f in fins.values()if f['vertex']==vid}
        incident={i for j in meet for i,_ in uses[j]}
        require(len(meet)==len(incident)==3 and all(j in actualLines for j in meet),'nonrectangular vertex link',vertex=vid)
        require(len({tuple(sorted(f for f,j in uses[k]))for k in meet})==3,'vertex face link not simple triangle',vertex=vid)
        vertexProof.append([vid,sorted(meet),sorted(incident)])
    volBox=F(1)
    for a,b0 in levels:volBox*=b0-a
    axial=levels[capAxis][1]-levels[capAxis][0]
    volHoles=axial*sum(r*r for _,__,r,___,____ in bore)
    # Strict positive material volume follows already from disjoint disks in open box.
    # The rational inequality with pi<4 is a second independent sufficient check.
    require(volBox>4*volHoles,'positive material volume lower bound refused')
    return dict(passed=not radiusRefusals,reason='literal bore radius mismatch' if radiusRefusals else None,
                radiusRefusals=radiusRefusals,rawBody=body,solidRegion=solid,voidRegion=void,solidShell=carry,frontVoidShell=back,
                faceCount=len(sf),closedFaceGraph=True,faces=sf,sharedFaceMembershipEqual=True,
                boxVolumeMetresCubed=fraction(volBox),nominalBorePiCoefficientMetresCubed=fraction(volHoles),
                occupancy=None if radiusRefusals else 'closed exact box with four disjoint full-height open cylindrical bores removed and native outward boundary retained',
                axes=capAxis,planes=planeProof,bores=[dict(face=f,capRings=[q[0],q[1]])for f,c,r,rmax,q in bore],
                disjointDiskSquaredMargins=clearance,vertexLinks=vertexProof,loopCount=len(seenLoop),finCount=len(seenFin),edgeCount=len(edges))

try: out=verify()
except ValueError as e:
    out=dict(passed=False,reason=e.args[0],witness=e.args[1])
print(json.dumps(dict(file=p['h'],config=p['config'],partitionDigest=p['digest'],**out),sort_keys=True,separators=(',',':')))
