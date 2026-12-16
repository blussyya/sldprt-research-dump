"""EXP-175. Walk LWDATA and compare its default planes to the feature archive."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE/'EXP170'))
from names import inputs

planes = {(d,i):v for d,i,_,v in json.loads(
    gzip.decompress((HERE/'EXP173/ranges.json.gz').read_bytes())) if v}
tokens = []
stats = Counter()
group = Counter()
cases = []
axis = Counter()
boxes = Counter()
variants = Counter()


def close(x,y):
    return abs(x-y)<=1e-12


def same(x,y):
    return all(close(a,b) for a,b in zip(x,y,strict=True))


def box(parts):
    center,hi,lo,r = parts[:3],parts[3:6],parts[6:9],parts[9]
    assert all(a>=b for a,b in zip(hi,lo))
    mean = [(a+b)*.5 for a,b in zip(hi,lo)]
    half = math.dist(hi,lo)/2
    return center,hi,lo,r,same(mean,center),close(half,r)


class Stream:
    def __init__(self,b):
        self.b = b
        self.pos = 0

    def read(self,fmt):
        values = struct.unpack_from('<'+fmt,self.b,self.pos)
        self.pos += struct.calcsize('<'+fmt)
        return values

    def text(self):
        tag,n = self.read('3sB')
        assert tag==b'\xff\xfe\xff' and n!=255
        return self.read(str(2*n)+'s')[0].decode('utf-16le')

    def tag(self,cls,first=True):
        ref, = self.read('H')
        if not first:
            assert 0x8000<ref<65535
            return ref
        assert ref==65535
        version,n = self.read('HH')
        assert version==1 and n==len(cls)
        assert self.read(str(n)+'s')[0]==cls.encode('ascii')


def check_axis(x):
    start,end,p,d = (x[i:i+3] for i in range(0,12,3))
    mid,hi,lo,r,centered,diagonal = box(x[12:])
    assert centered and diagonal
    assert close(math.hypot(*d),1)
    length = math.dist(start,end)
    assert same([a-b for a,b in zip(end,start)],[a*length for a in d])
    assert same(hi,[max(a,b) for a,b in zip(start,end)])
    assert same(lo,[min(a,b) for a,b in zip(start,end)])
    axis['startEqualsPoint'] += int(start==p)
    proj = sum((a-b)*c for a,b,c in zip(p,start,d))
    axis['pointOnLine'] += int(same(p,[a+proj*c for a,c in zip(start,d)]))


def check_plane(r,d,i,ident,name,j,rf):
    x = r.read('25d')
    origin,normal = x[:3],x[3:6]
    mid,hi,lo,rad,centered,diagonal = box(x[6:16])
    assert centered and diagonal
    rot = x[16:]
    assert same(normal,rot[2::3])
    stats['normalAsRow'] += int(same(normal,rot[6:9]))
    for row in range(3):
        for col in range(3):
            assert close(sum(rot[k*3+col]*rot[k*3+row] for k in range(3)),int(row==col))
    r.read('8s')
    translation = r.read('3d')
    assert same(translation,[-sum(origin[i]*rot[i*3+k] for i in range(3)) for k in range(3)])
    stats['zeroTranslation'] += int(same(translation,[0,0,0]))
    scale, = r.read('d')
    assert scale==1
    r.read('12s')
    limits = r.read('4d')
    kind = r.text()
    variants[kind] += 1
    size = [limits[0]-limits[1],limits[2]-limits[3]]
    assert close(math.hypot(*size)/2,rad)
    predicted = [abs(rot[k*3])*size[0]+abs(rot[k*3+1])*size[1] for k in range(3)]
    if not same(predicted,[a-b for a,b in zip(hi,lo)]):
        cases.append([d,i,ident,'signed widths'])
    widths = [abs(rot[k*3]*size[0])+abs(rot[k*3+1]*size[1]) for k in range(3)]
    assert same(widths,[a-b for a,b in zip(hi,lo)])
    if j>=3:
        return
    assert kind=='moDefaultRefPlnData_c'
    raw = rf['data']
    a,_,id0,_,p,q,_ = planes[d,rf['id']][j]
    assert id0==ident
    tag = Stream(raw)
    tag.pos = a+2
    stats['sameName'] += int(tag.text()==name)
    mat = struct.unpack_from('<9d',raw,p+49) if raw[p+48] else (1,0,0,0,1,0,0,0,1)
    assert origin+normal==struct.unpack_from('<6d',raw,p) and mat==rot
    stats['rotations'] += 1
    assert same(struct.unpack_from('<4d',raw,q+33),limits)
    if q+104<=planes[d,rf['id']][j][-1]:
        stats['withCenter'] += 1
        c = struct.unpack_from('<3d',raw,q+80)
        if not same(c,mid):
            cases.append([d,i,ident,'feature center'])
        shifted = [c[k]+rot[3*k]*(limits[0]+limits[1])*.5+rot[3*k+1]*(limits[2]+limits[3])*.5
                   for k in range(3)]
        assert same(shifted,mid)


def visit(f):
    d = f['sha'][:8]
    code = int(f['version'])
    configs = {s['name'].split('-')[1]:s for s in f['streams'] if s['type']=='Config-N'}
    archives = {s['name'].split('-')[1]:s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures'}
    for s in f['streams']:
        if s['type']!='Config-N-LWDATA':
            continue
        num = s['name'].split('-')[1]
        rf = archives.get(num)
        if rf is None:
            rf = configs[num]
        assert (d,rf['id']) in planes
        i = s['id']
        b = s['data']
        assert s['totals']=={'outside':len(b)}
        stats['streams'] += 1
        stats['bytes'] += len(b)
        r = Stream(b)
        # EXP-142: the first triple and box midpoint can differ.
        r.read('I')
        _,_,_,_,mid,rad = box(r.read('10d'))
        copies = configs[num]['data'].count(b[4:76])
        boxes['copies'+str(copies)] += 1
        boxes['mid'+str(int(mid))+'radius'+str(int(rad))] += 1
        if not mid or not rad:
            cases.append([d,i,None,'header midpoint' if not mid else 'header radius'])
        r.read('d')
        r.tag('gcXhatch_c')
        r.text()
        r.read('40s' if code>=11000 else '28s')
        rows = []
        for key,cls,label in [('plane','moLWPlaneNodeData_c','moRefPlane_c'),
                              ('axis','moLWAxisNodeData_c','moRefAxis_c'),
                              ('point','moLWRefpointNodeData_c','moRefPoint_c'),
                              ('system','moLWCSysNodeData_c','moCoordSys_c')]:
            if key=='point':
                r.read('2I' if code==3400 else '3I')
                if code<15000:
                    break
            n, = r.read('I' if key in ('point','system') else 'H')
            if key=='plane':
                assert n>=3
            group[key] += n
            for j in range(n):
                start = r.pos
                ref = r.tag(cls,j==0)
                if j==1:
                    repeat = ref
                elif j>=2:
                    assert repeat==ref
                assert r.text()==label
                name = r.text()
                pos = r.pos
                ident,a,c = r.read('III')
                if key=='plane':
                    check_plane(r,d,i,ident,name,j,rf)
                elif key=='axis':
                    check_axis(r.read('22d'))
                elif key=='point':
                    r.read('3d')
                else:
                    r.read('116s')
                rows.append([key,ident,start,pos,r.pos])
        assert r.pos==len(b),(d,i,r.pos,len(b))
        tokens.append([d,i,rows])


root,maps,out = map(Path,sys.argv[1:])
for f in inputs(root,maps):
    visit(f)
body = json.dumps(tokens,separators=(',',':')).encode()
out.write_bytes(gzip.compress(body,mtime=0))
print(json.dumps(dict(summary=stats,groups=group,header=boxes,axis=axis,planes=variants,
                      exceptions=cases,rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))
