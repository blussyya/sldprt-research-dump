from collections import Counter
import json,math,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

T=1e-9
MARK=bytes.fromhex('ffffffffffffffff000080bf')
POINT=struct.pack('<dQH',1,0,14)
def decl(name):
    s=name.encode()
    return b'\xff\xff'+struct.pack('<HH',1,len(s))+s
def u16(b,a):
    return struct.unpack_from('<H',b,a)[0]
def u32(b,a):
    return struct.unpack_from('<I',b,a)[0]
def xyz(b,a):
    return struct.unpack_from('<3d',b,a)
def locations(b,k,a,z):
    return [a+m.start() for m in re.finditer(re.escape(k),b[a:z])]
def decode(b,a,z,endpoint_info,copy_info):
    marks=locations(b,MARK,a,z)
    start,=[m-19 for m in marks if 0x8000<=u16(b,m-21)<0xffff
            and 1<=u16(b,m-19)<40 and u16(b,m-17)==0]
    marks=[m for m in marks if m>=start+19]
    n=u16(b,start)
    assert 1<=n<40 and len(marks)>n
    line0=marks[n]-13
    line_hdr=line0-6
    pts=[]
    point_offsets=[]
    for j,m in enumerate(marks[:n]):
        p=m-15
        q=marks[j+1]-15 if j+1<n else line_hdr
        assert j or p==start+4
        key,=locations(b,POINT,p,q)
        pos=key+len(POINT)
        assert pos+24<q
        x=xyz(b,pos)
        assert all(math.isfinite(v) for v in x)
        pts.append(x)
        point_offsets.append([p,pos,q,u32(b,p+6)])
    k=u16(b,line_hdr)
    line_end=line0+92*k
    assert k==len(marks)-n and line_end<z
    lines={}
    line_offsets=[]
    secondary=set()
    for j,m in enumerate(marks[n:]):
        p=line0+92*j
        assert m==p+13
        Pno,s=struct.unpack_from('<II',b,p)
        u,v=struct.unpack_from('<HH',b,p+72)
        assert u<n and v<n and u!=v and Pno not in lines and s not in secondary
        assert struct.unpack_from('<d',b,p+80)[0]==-1
        lines[Pno]=(u,v)
        secondary.add(s)
        line_offsets.append([p,p+72,Pno,s,u,v])
    choose,=locations(b,decl('moContourChooser_c'),line_end,z)
    arr,=locations(b,decl('suObArray'),choose,z)
    count_at=arr+len(decl('suObArray'))
    count=u16(b,count_at)
    assert count==2
    first=count_at+2
    assert b.startswith(decl('moSketchChain_c'),first)
    chain0=first+len(decl('moSketchChain_c'))
    chain_tag_at=chain0+90
    chain_tag=u16(b,chain_tag_at)
    assert 0x8000<=chain_tag<0xffff
    assert b.startswith(decl('moNetBlend_c'),chain_tag_at+2+90+12)
    handles=[]
    rails=[]
    for ordinal,p in enumerate((chain0,chain_tag_at+2)):
        n,Pno,flag,m,kind,sentinel=struct.unpack_from('<HIHIIi',b,p)
        assert (n,flag,m,kind,sentinel)==(1,1,ordinal,6,-1)
        assert Pno in lines and Pno not in secondary
        assert u16(b,p+40)==2
        pair=[]
        for q in (p+42,p+54):
            tag,slot,sentinel,word=struct.unpack_from('<HHiI',b,q)
            assert 0x8000<=tag<0xffff and slot<len(pts) and sentinel==-1 and word==0
            pair.append((tag,slot))
        assert len({q[0] for q in pair})==1
        slots=[q[1] for q in pair]
        assert tuple(slots)==lines[Pno][::-1]
        rail=[pts[j] for j in slots]
        rails.append(rail)
        handles.append([p,p+90,Pno,m,slots,pair[0][0]])
    assert handles[0][-1]==handles[1][-1]
    for selector,_,_,a0,z0,_edge,_profile,_feature in endpoint_info['rows']:
        rail=rails[selector-1]
        assert min(math.dist(x,xyz(b,a0)) for x in rail)<=T
        assert min(math.dist(x,xyz(b,z0)) for x in rail)<=T
        assert min(math.dist(x,xyz(b,a0)) for x in rails[2-selector])>T
        assert min(math.dist(x,xyz(b,z0)) for x in rails[2-selector])>T
    a,b0=rails[0]
    c,d=rails[1]
    polygon=[a,b0,d,c]
    reversed_control=[a,b0,c,d]
    F=copy_info['fields']
    m=struct.unpack_from('<9d',b,F['rotation'])
    t=xyz(b,F['translation'])
    atoms=struct.unpack_from('<3I',b,F['atomCount']+4)
    ordinals=struct.unpack_from('<3I',b,F['matrixOrdinals'])
    assert ordinals==(0,1,2)
    def step(v):
        return tuple(sum(m[3*j+k]*v[j] for j in range(3))+t[k] for k in range(3))
    copies={}
    for a in atoms:
        polygon=list(map(step,polygon))
        copies[a]=polygon
    return dict(original=[*rails[0],*rails[1][::-1]],copies=copies,flipped=reversed_control,
                sketchHeader=[start,start+4],points=point_offsets,linesHeader=[line_hdr,line0],
                lines=line_offsets,chainArray=[count_at,first,chain_tag_at],chains=handles)
def inside_edges(polygon,raw):
    ring,=raw[5]
    assert len(ring)==4 and all(x[3]=='line' and len(x[5])==2 for x in ring)
    pairs=[x[5] for x in ring]
    pred=list(zip(polygon,polygon[1:]+polygon[:1]))
    out=[]
    for a,b in pred:
        opts=[]
        for c,d in pairs:
            f=(math.dist(a,c),math.dist(b,d))
            r=(math.dist(a,d),math.dist(b,c))
            if max(f)<=T:
                opts.append((f,(a,c),(b,d)))
            if max(r)<=T:
                opts.append((r,(a,d),(b,c)))
        if len(opts)==1:
            out.append(opts[0])
    return out

R=[]
E=json.load(open(sys.argv[4]))
M=json.load(open(sys.argv[5]))
for f in inputs(*map(Path,sys.argv[1:3])):
    if not f['sha'].startswith('d0d61cde'):
        continue
    assert f['version']==16000
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    roles={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
    s=next(x for x in f['streams'] if x['id']==10)
    b=s['data']
    nodes=sorted((a,j,roles[j,n]) for a,_,j,n in candidates(b,features_tag(b)) if (j,n) in roles)
    a,=[v[0] for v in nodes if v[1:]==(169,'Sketch')]
    z=next(v[0] for v in nodes if v[0]>a)
    assert b[a-len(decl('mo3DProfileFeature_c')):a]==decl('mo3DProfileFeature_c')
    R.append(decode(b,a,z,E,M))
plan,=R
((cfg,history),)=json.load(open(sys.argv[3]))['rows']
assert cfg==1
C=Counter()
results=[]
maxError=0.0
for phase,stage,attrs,faces,_types in history:
    for f in faces:
        owner=f[0]
        atom,=[o[0] for a,k,o in attrs if a==owner and k=='ATOM_ID_2001']
        poly=plan['original'] if atom==118 else plan['copies'][atom]
        edges=inside_edges(poly,f)
        n=len(edges)
        assert n==4
        for metric,*pairs in edges:
            maxError=max(maxError,*metric)
            C['edgeEndpointComparisons']+=2
            C['bitExactEndpointTriples']+=sum(struct.pack('<3d',*a)==struct.pack('<3d',*z) for a,z in pairs)
            C['float32MetreEndpointTriples']+=sum(struct.pack('<3f',*a)==struct.pack('<3f',*z) for a,z in pairs)
            C['float32MillimetreEndpointTriples']+=sum(
                struct.pack('<3f',*(u*1000 for u in a))==struct.pack('<3f',*(u*1000 for u in z)) for a,z in pairs)
        C['trimEdges']+=n
        C['sourceSheets' if atom==118 else 'copySheets']+=1
        C['shiftedSheetMatches']+=int(len(inside_edges([(x+1e-6,y,z) for x,y,z in poly],f))==4)
        if atom==118:
            C['reversedRailCompleteMatches']+=int(len(inside_edges(plan['flipped'],f))==4)
        results.append([phase,stage,atom,owner,f[1],n])
assert C['sourceSheets']==4 and C['copySheets']==9
assert C['shiftedSheetMatches']==C['reversedRailCompleteMatches']==0
for k in ('original','copies','flipped'):
    del plan[k]
print(json.dumps(dict(counts=C,rows=results,archive=plan,maxEndpointErrorMetres=maxError),indent=2,sort_keys=True))
