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
deriv={r[1] for r in read(sys.argv[3])['edgeEnds'] if r[0]=='iceDerivedLastFaceEnd'}
assert len(deriv)==4

C=Counter();out=[]
for d,i,c,at,names,states in read(sys.argv[1])['rows']:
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
    ids={p:ident for ident,u,v,p in sk['lines'] if ident>0 and p in sk['chain'][0]}
    first=(names[0][2]=='@shortChooserFirst',names[0][5])
    all_alt=[]; direct_heads=[]; alt_heads=[]
    saved_order=[(row[2]=='@shortChooserFirst',row[5]) for row in names[1:]]
    def orientation(ring):
        if any(saved_order==ring[j:]+ring[:j] for j in range(len(ring))):return 'forward'
        if any(saved_order==ring[::-1][j:]+ring[::-1][:j] for j in range(len(ring))):return 'reverse'
        return 'neither'
    orient_p=[];orient_id=[]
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
            actual_alt={(is_cap,p if is_cap else ids[p]) for is_cap,p in actual}
            head=roles[index]
            alt_head=(head[0],head[1] if head[0] else ids[head[1]])
            if wanted==actual and first==head:
                direct_heads.append([phase,state,nid,head])
                orient_p.append(orientation([roles[p] for p in nbrs]))
            C['shiftedIdControl'] += {(is_cap,value if is_cap else value+1)
                                       for is_cap,value in wanted} == actual_alt
            if wanted==actual_alt:
                all_alt.append([phase,state,nid,head,alt_head,support,nid==support])
                if first==alt_head:
                    alt_heads.append([phase,state,nid,head])
                    orient_id.append(orientation([(cap,p if cap else ids[p]) for cap,p in (roles[v] for v in nbrs)]))

            C['roleSwapControl']+={(not x,n) for x,n in wanted}==actual
            C['shiftedPControl']+={(x,n if x else n+1) for x,n in wanted}==actual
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
    C['checkedReference']+=1
    C['rings.'+str(orient_p)+':'+str(orient_id)]+=1
    C['onePMatchAndFirstNamesIt']+=len(direct_heads)==1
    C['oneIdMatchAndFirstNamesIt']+=len(alt_heads)==1
    C['oneIdMatch']+=len(all_alt)==1
    C['noPButOneId']+=not hits and len(all_alt)==1
    C['noPButFirstNamesId']+=not hits and len(alt_heads)==1
    if hits and all_alt:
        same = {(q[0],q[1],q[3]) for q in hits}=={tuple(q[:3]) for q in all_alt}
        C['samePointerByBoth']+=same
        C['differentPointerByBoth']+=not same
        C['distinctIdIsSupport']+=not same and len(all_alt)==1 and all_alt[0][-1]
    C['POnly']+=len(hits)==1 and not all_alt
    C['idOnlyNamesSupport']+=not hits and len(all_alt)==1 and all_alt[0][-1]
    C['idOnlyHasDerivedName']+=not hits and len(all_alt)==1 and d in deriv


    out.append([d,i,c,at,owner,sorted(wanted),hits,sorted(nearest)[:2] if not hits else [],all_alt,direct_heads,alt_heads,orient_p,orient_id])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
