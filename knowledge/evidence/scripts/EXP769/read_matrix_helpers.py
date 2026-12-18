from collections import Counter
import json,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,199,203)]
from arrays import inputs
from source_refs import body_width
from feature_nodes import candidates,features_tag,xml

def decl(name):
    b=name.encode()
    return b'\xff\xff'+struct.pack('<HH',1,len(b))+b

def unpack(b,p,kind):
    return struct.unpack_from('<'+kind,b,p)

HELPER=decl('moMatrixIndexHelper_c')
ARRAY=decl('suUIntArray')

def read(b,a):
    p=a+len(HELPER)
    n,=unpack(b,p,'H')
    assert 1<=n<=40 and b.startswith(ARRAY,p+2)
    at=p+2
    total=0
    groups=[]
    class_tag=None
    for j in range(n):
        if j:
            tag,=unpack(b,at,'H')
            assert 0x8000<=tag<0xffff and class_tag in (None,tag)
            class_tag=tag
        h=at+(2 if j else len(ARRAY))
        count,=unpack(b,h,'I')
        assert 1<=count<=8192
        vals=unpack(b,h+4,f'{count}I')
        end=h+4+4*count
        total+=count
        assert unpack(b,end,'I')==(total,)
        groups.append([at,h,end,end+4,list(vals)])
        at=end+4
    assert unpack(b,at,'H')==(n,)
    return p,at,at+2,groups

def component(b,start,code):
    outer,inner,marker=unpack(b,start,'HHH')
    assert 0x8000<=outer<0xffff and 0x8000<=inner<0xffff and marker==2
    a=start+4
    width=body_width(code)
    if width>=67:
        assert b[a+43:a+59]==bytes([255])*16
    z=a+width
    face,n=unpack(b,z,'HI')
    assert 0<face<0x7fff and 1<=n<=40
    kinds=unpack(b,z+6,f'{n}I')
    first,second=unpack(b,a+7,'II')
    assert first==second==kinds[0]
    return [outer,inner,a,z,face,n,list(kinds),first,second]

C=Counter({'shiftedComponentMatches':0})
R=[]
for f in inputs(*map(Path,sys.argv[1:3])):
    d=f['sha'][:8]
    code=f['version']
    kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    if kw is None:
        continue
    names={(int(v.get('id')),v.get('Name')):v.tag for v in xml(kw) if v.get('id') and v.get('Name')}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        for m in re.finditer(re.escape(HELPER),b):
            a=m.start()
            p,q,z,arrays=read(b,a)
            comp=component(b,z,code)
            for shift in (-2,2):
                try:
                    component(b,z+shift,code)
                except (AssertionError,struct.error):
                    pass
                else:
                    C['shiftedComponentMatches']+=1
            C['literalHelpers']+=1
            C['countedArrays']+=len(arrays)
            C['arrayWords']+=sum(len(r[-1]) for r in arrays)
            C['firstComponentKindsRepeated']+=1
            chosen=None
            if d=='c613782b':
                before=a-60
                tag,doc,feature,stamp=unpack(b,before-12,'HHII')
                nodes=[(pa,j,names[j,n]) for pa,_,j,n in candidates(b,features_tag(b)) if (j,n) in names]
                near=[v for v in nodes if v[0]<before][-1]
                source,=[v for v in nodes if v[1]==feature and v[2]=='Extrusion']
                assert (tag&0x8000) and 0<doc<0x7fff and source[0]<near[0]<before
                assert near[1]==163 and feature==139
                chosen=[s['name'].removesuffix('-ResolvedFeatures'),before,feature,source[0],near[0],near[1]]
                C['originalPatternSourceOwners']+=1
            R.append([d,s['id'],code,a,p,q,z,arrays,comp,chosen])
print(json.dumps(dict(counts=C,rows=sorted(R)),indent=2,sort_keys=True))
