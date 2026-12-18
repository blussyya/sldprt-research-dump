"""EXP-803. Predict the held-out mid-plane body before reading its native faces."""
import json,math,struct,sys
from itertools import product,permutations as arrangements
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (225,486,594,790)]
from placements import planes,pose,REF
from references import tag as reference_tag
from regions import inputs,arrays,group,chains,slots,R,closed,permutations
from extrusion_end_headers import feature_header,CLASS,FROM
from verify_template_radii import tag,read_parameter
from names import candidates,features_tag
from normalize_step_splits import normalize
T=1e-9
U=1e-10

def calculate(root,maps):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='5b4e6bab')
    d,c=f['sha'][:8],f['version']
    assert c==13000
    s=next(s for s in f['streams'] if s['id']==8)
    b=s['data']
    lw=next(t for t in f['streams'] if t['type']=='Config-N-LWDATA' and t['name'].rsplit('-',1)[0]==s['name'].rsplit('-',1)[0])
    p=b.index(REF)+len(REF);q,k=reference_tag(b,p,len(b))
    assert k[2]=='class'
    at,ident,_,_,_,mat,V,*_=pose(b,q,c)
    o,N,LW,W=planes(lw,c)[ident]
    assert mat==LW==(1.,0.,0.,0.,1.,0.,0.,0.,1.) and V==W==o==(0.,0.,0.) and N==(0.,0.,1.)
    first,=[row for row in arrays(b,c) if row[:2]==(5947,28678)]
    _,_,P,L,A,_=first
    X=[struct.unpack_from('<2d',b,x[3]+2) for x in P]
    tables=slots(b,first); raw={'line':L,'arc':A}
    a=b.index(R)-4;z,rs,_,_=group(b,a,c); _,j,ch=chains(b,z)
    ch0={q for _,_,g in ch for q in permutations(list(g))}
    keys=sorted({q[2] for g in rs for q in g[-1]})
    choices=[]
    for shift,field in product((0,1),(0,1)):
        for kinds in arrangements(('line','arc')):
            kmap=dict(zip(keys,kinds))
            selected=[]
            for _,_,_,route in rs:
                src=[]
                for _,_,key,index in route:
                    t=kmap[key];h=index+shift
                    found=tables[t][h] if h<len(tables[t]) else None
                    if found is None:
                        break
                    src.append((t,h,*found))
                if len(src)!=len(route) or tuple(r[field+2] for r in src) not in ch0:
                    break
                choices1=[(u,v) for _,_,_,_,u,v in src]
                if not closed(list(range(len(src))),{k:[p] for k,p in enumerate(choices1)}):
                    break
                selected.append(src)
            if len(selected)==len(rs):
                choices.append((shift,field,selected))
    (shift,field,profile),=choices
    assert shift==field==0 and sorted(map(len,profile))==[16,32]
    marks=(38346,38382)
    Y=[struct.unpack_from('<4d',b,q) for q in marks]
    assert Y==[(0.,0.,0.,1.)]*2 and b[marks[0]+32:marks[1]]==bytes.fromhex('00010000')
    p=b.index(tag('moExtrusion_c'),j)+len(tag('moExtrusion_c'))
    feature,=[r for r in candidates(b,features_tag(b)) if r[0]==p]
    assert feature[2]==30 and p==38462
    e=b.index(CLASS,p)+len(CLASS); end=FROM.search(b,e).start()
    assert feature_header(b,e)==(1,6,'literalDimension') and e==39420
    m=b.index(bytes.fromhex('fffeff02')+'D1'.encode('utf-16-le'),e,end)-2
    m,dep=read_parameter(b,m,'D1')  # little-endian f64, metres
    assert dep>0 and m==40075
    return (X,profile,raw,b,dep),[d,c,s['id'],a,z,j,ident,at,list(marks),e+16,m,dep]

def predictor(data,shift=0,fulldepth=False,flip=False,flip_semicircle=False,blind=False,shift_depth=0,drop_inner=False):
    X,P,raw,b,dep=data
    if blind:levels=(0,dep)
    elif fulldepth:levels=(-dep,dep)
    else:levels=(-(dep+shift_depth)/2,(dep+shift_depth)/2)
    def point(j,z): return (X[j][0]+shift,X[j][1],z)
    def arc(s,z):
        t,h,p,k,u,v=s
        if t=='line':return (point(u,z),point(v,z),30,None,None,None,None)
        idx=struct.unpack_from('<H',b,raw[t][h][2])[0]
        C=point(idx,z);U,V=point(u,z),point(v,z)
        vec=lambda a:(a[0]-C[0],a[1]-C[1])
        a,d=vec(U),vec(V)
        r=math.hypot(*a);assert abs(r-math.hypot(*d))<T and r>T
        angle=math.atan2(a[0]*d[1]-a[1]*d[0],a[0]*d[0]+a[1]*d[1])%(2*math.pi)
        if abs(angle-math.pi)<=1e-12: angle=math.pi
        assert T<angle<2*math.pi-T
        if flip or (flip_semicircle and abs(angle-math.pi)<1e-12):angle-=2*math.pi
        alpha=math.atan2(a[1],a[0])+angle/2
        mid=(C[0]+r*math.cos(alpha),C[1]+r*math.sin(alpha),z)
        return (U,V,31,r,C,abs(angle),mid)
    if drop_inner:
        P=[seq for seq in P if len(seq)==32]
    cap=[(z,[[arc(s,z) for s in seq] for seq in P]) for z in levels]
    return cap

def ends(a,b,c,d):
    return min(max(math.dist(a,c),math.dist(b,d)),max(math.dist(a,d),math.dist(b,c)))

def edge(A,B):
    a,b,k,r,C,t,m=A
    p,q,h,v,_,s,n,*_=B
    if k!=h:return math.inf
    e=ends(a,b,p,q)
    if k==31:
        if abs(r-v)>T or abs(t-s)>U:return math.inf
        e=max(e,math.dist(m,n))
    return e

def ring(A,B):
    if len(A)!=len(B):return math.inf
    return min(max(edge(a,b) for a,b in zip(A,g[i:]+g[:i])) for g in (B,B[::-1]) for i in range(len(g)))

def verify(cap,faces):
    found,e=Counter(),0.
    used=set()
    for z,LL in cap:
        hit=[]
        for f,k,O,N,_,L in faces:
            if k!=50 or abs(abs(N[2])-1)>U or abs(O[2]-z)>T or len(L)!=2:continue
            w=min(max(ring(a,b) for a,b in zip(LL,R)) for R in (L,L[::-1]))
            if w<=T:hit.append((f,w))
        if len(hit)!=1:return None
        f,w=hit[0];used.add(f);e=max(e,w);found['capFaces']+=1;found['capLoops']+=len(LL)
    line=lambda p,q:(p,q,30,None,None,None,None)
    for x,y in zip(cap[0][1],cap[1][1]):
        for A,B in zip(x,y):
            a,b,typ,r,C,_,_=A;c,d,*_=B
            expect=[A,line(b,d),B,line(c,a)]
            hit=[]
            for f,k,O,N,v,L in faces:
                if f in used or k!=(50 if typ==30 else 51) or len(L)!=1:continue
                if k==50:
                    if abs(N[2])>U or max(abs(sum((p[i]-O[i])*N[i] for i in range(3))) for p in (a,b,c,d))>T:continue
                    support=0.
                else:
                    if abs(abs(N[2])-1)>U or math.dist(O[:2],C[:2])>T or abs(r-v)>T:continue
                    support=max(math.dist(O[:2],C[:2]),abs(r-v))
                w=ring(expect,L[0])
                if w<=T:hit.append((f,max(w,support)))
            if len(hit)!=1:return None
            f,w=hit[0];used.add(f);e=max(e,w);found['planeSides' if typ==30 else 'cylinderSides']+=1
    if len(used)!=len(faces):return None
    return {'counts':found,'maxErrorMetres':e}

def main(root,maps,native,step,dest):
    data,fields=calculate(root,maps)
    prediction=predictor(data)
    modes=[dict(shift=1e-6),dict(fulldepth=True),dict(flip=True),dict(flip_semicircle=True),dict(blind=True),dict(shift_depth=1e-6),dict(drop_inner=True)]
    controls=[predictor(data,**g) for g in modes]
    d,c,rows=json.loads(native.read_text())
    assert (d,c)==tuple(fields[:2])
    (i,section,state,(obj,)),=[row for row in rows if row[3]]
    atom,mod,faces=obj
    assert (i,section,state,atom,mod)==(8,0,'final',101,30)
    result=verify(prediction,faces)
    control_results=[verify(g,faces) for g in controls]
    source_arc_spans=sorted(Counter(round(x[5],12) for L in prediction[0][1] for x in L if x[2]==31).items())
    assert result is not None and not any(control_results)
    step_sha,step_faces=json.loads(step.read_text())
    assert verify(prediction,step_faces) is None
    step_faces,step_seams=normalize(step_faces)
    step_result=verify(prediction,step_faces)
    assert step_result is not None and step_result['counts']==result['counts']
    assert all(verify(g,step_faces) is None for g in controls)
    dest.write_text(json.dumps(dict(result=result,fields=fields,native=[i,section,state,atom,mod],
                                    arcSpans=source_arc_spans,controls=modes,
                                    step=[step_sha,step_seams,step_result]),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
