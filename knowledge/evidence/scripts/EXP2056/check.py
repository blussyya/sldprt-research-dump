from pathlib import Path
from struct import unpack_from
from hashlib import sha256
from collections import Counter,defaultdict
from xml.etree import ElementTree as ET
import base64,json,lzma,re,sys
sys.dont_write_bytecode=True
S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP170'))
from names import features_tag,candidates
prior=json.load(lzma.open(S/'EXP1455/proof.json.xz'))
unmarked={(r['h'],f[2][3],f[0],f[2][-1])for r in prior for f in r['unmarked']}
assert len(unmarked)==16
E2048=json.load(lzma.open(S/'EXP2048/census.json.xz'))
target={(r['h'],f['at'],b['atom'],b['modifier']):f['digest']for r in E2048['rows']for f in r['local']for b in f['scope']['bodies']if b['member']is None}
assert target.keys()==unmarked
selector={q['h']:q for q in json.load(lzma.open(S/'EXP1619/original.json.xz'))['rows']}
def literals(b):
    A=defaultdict(list)
    for m in re.finditer(rb'\xff\xff\x01\x00',b):
        a=m.start(); z=a+6+unpack_from('<H',b,a+4)[0]
        if z<=a+128 and z<=len(b) and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*_c',b[a+6:z]):
            A[z].append([a,b[a+6:z].decode('ascii')])
    return A
C=Counter();summary=Counter();typed=Counter();out=[];seen=set()
for r in json.load(sys.stdin):
    h=r['h']; rfs={}
    for i,(c,b) in r['rf']:
        b=base64.b64decode(b)
        F={(a,z,i):name for a,z,i,name in candidates(b,features_tag(b))}
        A=literals(b)
        rfs[i]=c,F,A,b
    kw=defaultdict(set)
    if r['keyword']:
        b=base64.b64decode(r['keyword'])
        assert b'<!DOCTYPE' not in b.upper()
        doc=ET.fromstring(b if b.startswith(b'<') else b[1:])
        for n in doc.iter():
            name=n.get('Name')
            i=n.get('id')
            if name and i and i.isascii() and i.isdecimal():
                kw[int(i),name].add(n.get('Type')or n.tag)
    for f in r['frames']:
        member=str(f['member']); C[member]+=1
        i,a,z,ident,suffix=f['feature']; c,F,A,b=rfs[i]
        name=F[a,z,ident]
        m=[x for x in f['attr'] if x[0]=='LAST_BODY_MODIFYING_FEATURE_ID']
        own=bool(m and m[0][1]==ident)
        cl=A.get(a,[])
        assert len(cl)<=1
        mark=kw.get((ident,name),set())
        state=selector[h]
        active=c==f['config'] and state['status']=='agrees' and state.get('xml')==c
        shift=[]
        for j in (-4,-2,2,4):
            shift.append([j, bool(A.get(a+j)),unpack_from('<I',b,z-4+j)[0]==ident])
        # Do not treat a shifted class alone or nearby raw integers as a binding.
        both=[d for d,*ys in shift if all(ys)]
        if cl and c==f['config']:
            typed[member,cl[0][1]]+=1
        roles=tuple(sorted(mark))
        key=(member,f['outerFlag'],f['nativeFlags'].get('state',[None,None])[-1],
             f['nativeFlags'].get('nom_geom_state',[None,None])[-1],f['nativeFlags'].get('body_type',[None,None])[-1],
             c==f['config'],own,active,bool(cl),roles)
        summary[key]+=1
        if f['member']is None:
            atom,=[v for k,v,_ in f['attr'] if k=='ATOM_ID_2001']
            k=(h,f['at'],atom,ident);assert own and active and target[k]==f['expandedDigest']
            seen.add(k)
        out.append(dict(h=h,**f,rfDigest=sha256(b).hexdigest(),classLiteral=cl,keywordRoles=roles,
                       modifierMatchesOwner=own,shifted=both,activeFeaturesModel=active,modelStatus=state['status']))
assert seen==unmarked and C=={'0':8,'1':265,'None':16}
print(json.dumps(dict(counts=C,patterns=[[*k,v]for k,v in sorted(summary.items(),key=lambda x:repr(x[0]))],
    typeCounts=[[*k,v]for k,v in sorted(typed.items())],rows=sorted(out,key=lambda r:(r['h'],r['stream'],r['frame']))),
    sort_keys=True,separators=(',',':')))
