"""EXP-808. Read the rectangular base from the old sketch and blind extrusion."""
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,203,213,225,594,790,807)]
from arrays import arrays,u16
from chains import CHAIN,records,entities,closed
from read_legacy_hexagon_pattern import parameter
from placements import planes,pose
from extrusion_end_headers import feature_header,CLASS,FROM
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import tag

T=1e-9


def order(edges):
    assert len(edges)==4
    for first,last in (edges[0],edges[0][::-1]):
        P=[first]
        for u,v in edges[1:]:
            P.append(last)
            if last==u:
                last=v
            elif last==v:
                last=u
            else:
                break
        else:
            if last==first:
                return P
    raise ValueError('the four saved edges do not close')


def main(root,maps,pattern,dest):
    K=json.loads(pattern.read_text())
    f=next(f for f in inputs(root,maps) if f['sha']==K['part'])
    s=next(s for s in f['streams'] if s['id']==K['stream'])
    c=f['version']
    assert c==6000 and s['type']=='Config-N-ResolvedFeatures'
    b=s['data']
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    roles={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
    F=sorted((p,i,roles[i,n]) for p,q,i,n in candidates(b,features_tag(b)) if (i,n) in roles)
    extrusion=b.index(tag('moExtrusion_c'))+len(tag('moExtrusion_c'))
    sketch=max((q for q in F if q[0]<extrusion),key=lambda q:q[0])
    assert sketch[1:]==(25,'Sketch')
    assert (extrusion,31,'Extrusion') in F
    new=b.index(tag('moAPattern_c'),extrusion)
    A,=[q for q in arrays(b,c) if sketch[0]<q[0]<q[1]<extrusion and len(q[3])==7]
    _,_,points,lines,arcs,_=A
    assert len(points)==6 and not arcs
    P,I=entities(b,A)
    mark=b.index(CHAIN,A[1],extrusion)
    tail,end,k,typ,choices=next(records(b,mark))
    (start,idsAt,t,ids),=choices
    assert (start,t,typ)==(mark,65535,6) and len(ids)==4 and closed(ids,P) is True
    loop=order([P[n][0] for n in ids])
    useId=order([I[n][0] for n in ids])
    assert set(loop)==set(useId) and closed([q+1 for q in ids],P) is not True
    E={struct.unpack_from('<I',b,l[1])[0]:l for l in lines
       if struct.unpack_from('<I',b,l[1])[0] in ids}
    assert len(E)==4 and all(struct.unpack_from('<I',b,q[4])[0]==4 for q in E.values())
    layout=next(x for x in f['streams'] if x['type']=='Config-N-LWDATA'
                and x['name'].rsplit('-',1)[0]==s['name'].rsplit('-',1)[0])
    LW=planes(layout,c)
    PP=[]
    for p in range(end,extrusion-20):
        if b[p:p+4]!=bytes.fromhex('02000000'):
            continue
        try:
            at,plane,stamp,kind,flag,R,T0,v,w,q=pose(b,p,c)
        except (AssertionError,struct.error):
            continue
        if plane in LW and (R,T0)==LW[plane][2:]:
            PP.append((p,at,plane,flag,R,T0,v,w))
    (p,at,plane,flag,R,T0,v,w),=PP
    O,N,LW_R,LW_T=LW[plane]
    assert plane==3 and flag==1 and O==T0==(0.,0.,0.) and N==(0.,1.,0.)
    XY=[struct.unpack_from('<2d',b,q[3]+2) for q in points]
    def world(q):
        x,y=XY[q]
        return tuple(O[j]+R[j*3]*x+R[j*3+1]*y for j in range(3))
    planeLoop=[world(i) for i in loop]
    e=b.index(CLASS,extrusion,new)+len(CLASS)
    assert feature_header(b,e)==(1,0,'shortDimension')
    z=FROM.search(b,e).start()
    d,depth=parameter(b,e,z,'D1')
    assert depth>0 and d==11509
    hi=[tuple(x+depth*n for x,n in zip(v,N)) for v in planeLoop]
    dxy=[math.dist(a,b) for a,b in zip(planeLoop,planeLoop[1:]+planeLoop[:1])]
    assert max(abs(dxy[j]-dxy[j+2]) for j in range(2))<=T
    dimensions=[dxy[0],dxy[1],depth]
    output=dict(part=K['part'],stream=s['id'],save=c,sketch=25,extrusion=31,
                pointSlots=loop,pointOffsets=[points[q][3]+2 for q in loop],
                chain=[mark,idsAt,end],edgeKeys=list(ids),bothNumberColumnsClose=True,
                planeRef=[p,at,plane,v-72,v,w],mode=[e+16,0],depth=[d,depth],
                dimensionsMetres=dimensions,capLevelsMetres=[planeLoop[0][1],hi[0][1]])
    dest.write_text(json.dumps(output,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
