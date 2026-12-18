"""EXP-810. Read the active chains of a profile with more region records."""
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,192,203,213,225,486,594,790)]
from arrays import arrays,u16
from virtual import recover
from chains import CHAIN,records,entities,closed
from regions import group,R,slots
from placements import planes,pose
from extrusion_end_headers import feature_header,CLASS,FROM
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import read_parameter,tag

T=1e-9
PART='50af9019'


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==PART)
    s=next(s for s in f['streams'] if s['id']==10)
    assert f['version']==18000 and s['type']=='Config-N-ResolvedFeatures'
    b=s['data'];c=f['version']
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    K={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(p,i,K[i,n]) for p,_,i,n in candidates(b,features_tag(b)) if (i,n) in K]
    E=b.index(tag('moExtrusion_c'))+len(tag('moExtrusion_c'))
    assert (E,39,'Extrusion') in F
    before=max(q for q in F if q[0]<E)
    assert before[1:]==(26,'Sketch')
    A=list(arrays(b,c));V,_=recover(b,c,A)
    G,=[q for q in A+[r[0] for r in V] if before[0]<q[0]<q[1]<E]
    _,stop,P,L,C,_=G
    assert len(P)==69 and len(L)==11 and len(C)==28
    a=b.index(R,stop,E)-4
    z,regions,_,_=group(b,a,c)
    assert len(regions)==30 and b[z:z+30]==bytes(30)
    counts=struct.unpack_from('<II',b,z+30)
    assert counts==(30,29) and b.startswith(CHAIN,z+38)
    Pids,Sids=entities(b,G)
    active={}
    cursor=z+38
    for q,w,g,k,opts in records(b,cursor):
        if len(active)==counts[1]:break
        found,=[r for r in opts if r[0]==cursor and closed(r[-1],Pids) is True]
        assert g not in active and k==6
        active[g]=[cursor,q,w,list(found[-1])]
        cursor=w
    assert (len(active),cursor)==(29,44070) and set(active)==set(range(1,30))
    slot=slots(b,G)
    by_keys={tuple(sorted(row[3])):(j,row) for j,row in active.items()}
    assert len(by_keys)==29
    cases=[]
    controls=[]
    omitted=[]
    assignment=[]
    for i,(start,h,stop,refs) in enumerate(regions):
        kind='line' if len(refs)==4 else 'arc'
        assert len(refs) in (1,4) and len({x[2] for x in refs})==1
        observed=[slot[kind][j][0] for _,_,_,j in refs]
        k0=tuple(sorted(observed))
        if k0 not in by_keys:
            omitted.append(i)
        else:
            ordinal,row=by_keys[k0]
            assert len(set(observed))==len(observed)
            assignment.append([i,ordinal])
        for shift in (-1,1):
            alt=[]
            for _,_,_,k in refs:
                j=k+shift
                if 0<=j<len(slot[kind]) and slot[kind][j] is not None:
                    alt.append(slot[kind][j][0])
            controls.append([i,shift,tuple(sorted(alt)) in by_keys])
        if k0 not in by_keys:
            continue
        if kind=='arc':
            (ref,)=refs
            j=ref[-1]
            p=C[j]
            x,y=struct.unpack_from('<HH',b,p[3])
            o=u16(b,p[2])
            assert x==y and o!=x
            cases.append([i,'circle',[P[o][3]+2,P[x][3]+2],row[0]])
        else:
            line={slot[kind][ref[-1]][0]:L[ref[-1]] for ref in refs}
            edges=[struct.unpack_from('<HH',b,line[q][3]) for q in row[3]]
            for U,W in (edges[0],edges[0][::-1]):
                walk=[U]
                for q,r in edges[1:]:
                    walk.append(W)
                    if W==q:W=r
                    elif W==r:W=q
                    else:break
                else:
                    if W==U:break
            assert len(set(walk))==4 and W==U
            cases.append([i,'line',[P[q][3]+2 for q in walk],row[0]])
    assert len(cases)==29 and sum(q[1]=='line' for q in cases)==1
    assert omitted==[0] and [29,2] in assignment
    assert sum(r[-1] for r in controls)==54
    planes0=planes(next(s1 for s1 in f['streams'] if s1['type']=='Config-N-LWDATA' and
                     s1['name'].rsplit('-',1)[0]==s['name'].rsplit('-',1)[0]),c)
    options=[]
    for j in range(cursor,E-42):
        if b[j:j+4]!=bytes.fromhex('02000000'):
            continue
        try:p=pose(b,j,c)
        except (AssertionError,struct.error):continue
        if p[1] in planes0 and (p[5],p[6])==planes0[p[1]][2:]:
            options.append((j,p))
    (j,p),=options
    assert p[1]==3 and j==44107 and p[4]==1
    O,N,M,D=planes0[p[1]]
    assert O==D==(0.,0.,0.) and N==(0.,1.,0.)
    mode=b.index(CLASS,E)+len(CLASS)
    assert feature_header(b,mode)==(1,0,'shortDimension')
    end=FROM.search(b,mode).start()
    d=b.index(bytes.fromhex('fffeff02')+'D1'.encode('utf-16-le'),mode,end)-2
    p1,dep=read_parameter(b,d,'D1')
    assert dep==0.007
    spans=[[f['sha'][:8],s['id'],z,z+30,'subsetProfile.leadUnknown'],
           [f['sha'][:8],s['id'],z+30,z+34,'subsetProfile.regionCount'],
           [f['sha'][:8],s['id'],z+34,z+38,'subsetProfile.activeChainCount']]
    out=dict(fields=spans,part=f['sha'],stream=s['id'],save=c,feature=39,sketch=26,
             regionRange=[a,z],counts=[z+30,*counts],chainEnd=cursor,omitted=omitted,regionToChainOrdinal=assignment,
             caps=[0.,dep],caseRows=cases,plane=[j,p[1],p[7]-72,p[7]],depth=[p1,dep],
             shiftedRegionSlots=[len(controls),sum(q[-1] for q in controls)])
    dest.write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
