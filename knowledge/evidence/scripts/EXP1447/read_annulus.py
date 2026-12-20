"""Read the two source circles, signed extrusion and four chamfer references."""
import base64
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zlib

S,R,F=map(Path,sys.argv[1:])
sys.path[:0]=[str(S/x)for x in ('EXP352','EXP225','EXP191')]
from older_sketch_arrays import MARK,group
from placements import planes
from manager import headers,manager,string

js=Path(__file__).with_name('read_config_streams.cjs')
src=json.loads(subprocess.check_output(['node',str(js),str(R),str(F)]))
data={k:base64.b64decode(v)for k,v in src['data'].items()}
b=data['Config-0']
a0=data['KeyWords__ZLB']
assert a0[:16]==bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
n,k=struct.unpack_from('<II',a0,16)
assert 24+k+8==len(a0) and a0[-8:]==bytes(8)
xml=zlib.decompress(a0[24:-8])
assert len(xml)==n
fe=ET.fromstring(xml[xml.index(b'<'):])
assert fe.tag=='Keywords'
u=lambda p:struct.unpack_from('<I',b,p)[0]
w=lambda p:struct.unpack_from('<H',b,p)[0]
d=lambda p:struct.unpack_from('<d',b,p)[0]
vec=lambda p:struct.unpack_from('<3d',b,p)
decl=lambda s:struct.pack('<3H',65535,1,len(s))+s.encode()
def find(s,a=0,z=None):
    marks=[m.start()for m in re.compile(re.escape(decl(s))).finditer(b,a,len(b)if z is None else z)]
    [p]=marks
    return p,p+len(decl(s))
def feature(s):
    x,p=find(s)
    z,t=string(b,p+2)
    assert 0x8000 <= w(p) < 65535
    return x,z,u(z+8),t
x,e,sketch,_=feature('moProfileFeature_c')
y,t,extrude,exname=feature('moExtrusion_c')
c,v,chamfer,chname=feature('Chamfer_c')
assert x<y<c
[ex]=[f for f in fe if f.tag=='Feature'and f.get('Name')==exname]
[ch]=[f for f in fe if f.tag=='Feature'and f.get('Name')==chname]
assert [f.text for f in ex if f.get('Name')=='D1']==['9']
assert [f.text for f in ch if f.get('Name')in ('D1','D2')]==['0.5','45°']

marks=[m.start()for m in re.finditer(re.escape(MARK),b)]
arrays=[]
for m in marks:
    p=m-14
    if not e<p<y:
        continue
    if g:=group(b,p,3400,marks):
        arrays.append((p,*g))
[a,z,pts,lines,arcs]=arrays.pop()
assert not arrays and len(pts)==4 and not lines and len(arcs)==2
xy=[struct.unpack_from('<2d',b,r[1]+2)for r in pts]
circles=[]
for start,record,end,l,r,centre in arcs:
    assert r==l and max(r,centre)<len(pts) and end-start==90
    radius=math.dist(xy[l],xy[centre])
    assert radius>0
    circles.append([xy[centre],radius,start,l,centre])
assert circles[0][0]==circles[1][0] and circles[0][1]!=circles[1][1]

planes0=planes({'data':data['Config-0-LWDATA']},3400)
_,inner=find('moCompRefPlane_c',0,x)
unit=w(inner)
assert unit>=0x8000
candidates=[]
for p in range(z+4,y-19):
    if not (0x8000<=w(p-4)<65535 and w(p-2)==unit and b[p:p+19]==b'\x02'+bytes(18)):
        continue
    s=p+19
    i,_,zero,kind,rot=struct.unpack_from('<II6sIB',b,s)
    if i not in planes0 or any(zero)or kind!=3 or rot!=0:
        continue
    q=s+19
    if q+39+20!=y or d(q+24)!=1 or b[q+32:q+35]!=bytes(3) or u(q+35)!=4:
        continue
    origin,normal,matrix,trans=planes0[i]
    assert (origin,normal,matrix,trans)==((0.,0.,0.),(0.,0.,1.),(1.,0.,0.,0.,1.,0.,0.,0.,1.),(0.,0.,0.))
    assert b[q:q+24]==struct.pack('<3d',*trans)
    candidates.append([p-4,s,i,q,q+39])
[pose]=candidates
endClass,_=find('moEndSpec_c',t,c)
assert t<endClass<c
def scalars(a,z,name,expect):
    tag=b'\xff\xfe\xff\x02'+name.encode('utf-16le')
    rows=[]
    for m in re.compile(re.escape(tag)).finditer(b,a,z):
        k=m.start(); p=k+30
        if b[k+16:k+20]==b'\xff'*4 and b[k+20:p]==bytes(10)and abs(d(p)-expect)<=1e-12:
            rows.append((p,d(p)))
    [r]=rows
    return r
depthAt,depth=scalars(endClass,c,'D1',0.009)
pts=[vec(depthAt+23),vec(depthAt+47)]
assert pts[0][:2]==pts[1][:2] and pts[1][2]-pts[0][2]==depth and pts[0][2]==0
assert sum(abs(math.dist(pts[0][:2],xy0)-r)<=1e-9 for xy0,r,_,_,_ in circles)==1
assert not any((vec(depthAt+23+j),vec(depthAt+47+j))==tuple(pts)for j in (-4,-2,2,4))

at,z0=find('moEdgeRef_c',v)
assert w(at-2)==4
p=z0+20
marks=[q for q in range(p,p+500)if len(set(b[q:q+8]))>=4 and b[q:q+8]==b[q+8:q+16]and b[q+16:q+18]==bytes(2)]
assert len(marks)==4 and marks[0]==p
F0=struct.Struct('<4H4I')
refs=[]
for m in marks:
    choices=[]
    for widths in itertools.product((24,28),repeat=3):
        pos=[m+18,m+18+widths[0],m+18+sum(widths[:2]),m+18+sum(widths)]
        q=[F0.unpack_from(b,t)for t in pos]
        if all(0x8000<=r[0]<65535 and r[1]==0 and 0x8000<=r[2]<65535 and r[4]==extrude for r in q)and len({r[2:7]for r in q})==1:
            choices.append([pos,q,widths])
    [[pos,q,widths]]=choices
    refs.append(dict(marker=m,starts=pos,words=[r[7]for r in q],widths=widths,
                     owner=q[0][4],second=q[0][5]))
near=scalars(marks[-1],marks[-1]+3500,'D1',.0005)
angle=scalars(marks[-1],marks[-1]+3500,'D2',math.pi/4)
HH,_=headers(data['CMgrHdr2'],3400)
MM=manager(data['CMgr'])
stamp=struct.unpack_from('<I',data['ModelStamps'],4)[0]
assert [r[4]for r in HH if r[3]==1]==[0]and [r[4]for r in HH if r[5]==stamp]==[0]and [r[3]for r in MM]==[0]
out=dict(file=src['file'],streams={k:hashlib.sha256(v).hexdigest()for k,v in data.items()},
         config=0,sketch=sketch,profileBounds=[a,z],pose=pose,circles=circles,
         signedLevels=[v[2]for v in pts],depth=[depthAt,depth],extrude=extrude,endClass=endClass,
         chamfer=chamfer,chamferAt=c,countAt=at-2,referenceClass=at,refs=refs,near=near,angle=angle)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
