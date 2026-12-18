from collections import Counter
import json,math,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (179,183,203)]
from arrays import inputs
from config import second,walk
T=1e-9
A=1e-12
C=Counter({'wrongMatrixCopies':0,'reverseAngleCopies':0,'shiftedAxisCopies':0})

def add(a,b):
    return tuple(x+y for x,y in zip(a,b))
def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))
def scale(a,s):
    return tuple(x*s for x in a)
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def mv(m,v):
    return tuple(sum(m[3*j+i]*v[j] for j in range(3)) for i in range(3))
def transpose(m):
    return tuple(m[3*i+j] for j in range(3) for i in range(3))
def close(a,b):
    return math.dist(a,b)<=T
def transform(m,t,p,n):
    for _ in range(n):
        p=add(mv(m,p),t)
    return p
def rodrigues(a,v,radians):
    cs,sn=math.cos(radians),math.sin(radians)
    return add(add(scale(v,cs),scale(cross(a,v),sn)),scale(a,dot(a,v)*(1-cs)))
def boundary(face):
    v,=face[5]
    assert len(v)==4 and all(x[3]=='line' and len(x[5])==2 for x in v)
    return [q[5] for q in v]
def outline(source,target,point):
    def test(v,w):
        a,b=[point(x) for x in v]
        c,d=w
        return close(a,c) and close(b,d) or close(a,d) and close(b,c)
    rows=boundary(source)
    refs=boundary(target)
    return sum(sum(test(v,w) for w in refs)==1 for v in rows)
def decl(n):
    m=n.encode()
    return b'\xff\xff'+struct.pack('<HH',1,len(m))+m
((_,native),)=json.load(open(sys.argv[3]))['rows']
W=json.load(open(sys.argv[4]))
scope=json.load(open(sys.argv[5]))
helper,=[r for r in W['rows'] if r[0]=='d0d61cde']
results=[]
for f in inputs(*map(Path,sys.argv[1:3])):
    if not f['sha'].startswith('d0d61cde'):continue
    ss={s['type']:s for s in f['streams']}
    g=ss['Config-N'];s=ss['Config-N-ResolvedFeatures']
    assert s['id']==scope['stream']==helper[1] and g['id']==scope['cfgStream']
    b=s['data'];owner=scope['moveFeatureNode']
    assert b[owner-len(decl('moMoveCopyBody_c')):owner]==decl('moMoveCopyBody_c')
    data=b.index(decl('moMoveCopyBodyData_c'),owner,helper[3])
    line=data+len(decl('moMoveCopyBodyData_c'))
    assert b.startswith(decl('moLineRef_w'),line)
    counted,=helper[7]
    ordinal=counted[-1]
    index_at=counted[1]+4
    assert ordinal==[0,1,2]
    count=owner+195
    n=struct.unpack_from('<I',b,count)[0]
    atoms=struct.unpack_from(f'<{n}I',b,count+4)
    assert atoms==(119,120,121) and n==len(ordinal)
    spans=[]
    walk(g['data'],second(g['data'],struct.unpack_from('<I',g['data'],14)[0]),16000,spans,'d0d61cde',g['id'])
    assert tuple(x[-1] for x in spans if x[2]=='atom' and x[-1] in atoms)==atoms
    axisAt=line+186
    A0,A1=struct.unpack_from('<3d',b,axisAt),struct.unpack_from('<3d',b,axisAt+24)
    assert A1==(0,-1,0)
    ma=data+567
    M=struct.unpack_from('<9d',b,ma)
    P0=ma+80
    V=struct.unpack_from('<3d',b,P0)
    assert struct.unpack_from('<d',b,P0+24)[0]==1
    angleAt=data+715
    theta=struct.unpack_from('<d',b,angleAt)[0]
    assert abs(theta-math.pi/2)<=A
    basis=[(1,0,0),(0,1,0),(0,0,1)]
    assert all(math.dist(mv(M,u),rodrigues(A1,u,theta))<=A for u in basis)
    assert math.dist(V,sub(A0,mv(M,A0)))<=A
    C['nativeStates']+=len(native)
    for phase,stage,attrs,faces,bodies in native:
        def body_for(j,modifier):
            found=[x[0] for x in attrs if x[1:] == ['ATOM_ID_2001',[j]]]
            if not found:return None
            v,=found
            assert [v,'LAST_BODY_MODIFYING_FEATURE_ID',[modifier]] in attrs
            face,=[x for x in faces if x[0]==v]
            assert [v,3] in bodies
            return face
        src=body_for(scope['atomId'],scope['sourceFeature'])
        if src is None:
            continue
        dst=[body_for(a,scope['moveFeature']) for a in atoms]
        if all(q is None for q in dst):
            C['knownSourceOnlyStates']+=1
            continue
        assert all(q is not None for q in dst)
        C['nativeStatesWithCopies']+=1
        proofs=[]
        for j,dst0 in enumerate(dst):
            rad=(j+1)*theta
            m0=lambda v:transform(M,V,v,j+1)
            r0=lambda v:add(A0,rodrigues(A1,sub(v,A0),rad))
            r1=lambda v:add(A0,rodrigues(A1,sub(v,A0),-rad))
            r2=lambda v:add((A0[0]+1e-6,*A0[1:]),rodrigues(A1,sub(v,(A0[0]+1e-6,*A0[1:])),rad))
            wrong=lambda v:transform(transpose(M),V,v,j+1)
            nominal=outline(src,dst0,m0)
            formula=outline(src,dst0,r0)
            assert nominal==formula==4
            assert math.dist(transform(M,(0,0,0),src[4]['n'],j+1),dst0[4]['n'])<=A
            C['matrixEdges']+=nominal
            C['axisAngleEdges']+=formula
            C['wrongMatrixCopies']+=outline(src,dst0,wrong)==4
            C['reverseAngleCopies']+=outline(src,dst0,r1)==4
            C['shiftedAxisCopies']+=outline(src,dst0,r2)==4
            proofs.append([ordinal[j],j+1,atoms[j],dst0[0],dst0[1],nominal])
        results.append([phase,stage,src[0],proofs])
assert C['matrixEdges']==36 and C['axisAngleEdges']==36
assert C['shiftedAxisCopies']==C['wrongMatrixCopies']==0 and C['reverseAngleCopies']==3
fields=dict(atomCount=count,atomIds=list(atoms),axis=axisAt,rotation=ma,translation=P0,angle=angleAt,matrixOrdinals=index_at)
print(json.dumps(dict(stream=helper[1],counts=C,rows=results,fields=fields),indent=2,sort_keys=True))
