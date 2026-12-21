from collections import Counter
import base64
import json
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET

scripts,scope=map(Path,sys.argv[1:])
sys.path[:0]=[str(scripts/x) for x in ('EXP170','EXP191','EXP210')]
from header_logs import count,declare
from manager import headers,manager,string
from names import ENV,candidates,pair_tag

SHIFT=(-4,-2,2,4)
BAD=(AssertionError,UnicodeError,ValueError,IndexError,struct.error)
TYPE={'moRevolution_c':'revolution','Chamfer_c':'chamfer','moCut_c':'cut',
      'moRefAxis_c':'referenceAxis','moCirPattern_c':'circularPattern','moLPattern_c':'linearPattern'}
DECLS={k:declare(k) for k in TYPE}

def log_rows(b):
    def cls(p,k,sch=1):
        d=declare(k,sch);assert b.startswith(d,p)
        return p+len(d)
    def tag(p,k):
        assert struct.unpack_from('<H',b,p)[0]==k
        return p+2
    p=cls(0,'moHeader_c')
    for j in range(2):
        p,n=count(b,cls(p,'su_CStringArray',0) if j==0 else tag(p,0x8003))
        for _ in range(n):
            p,_=string(b,p)
    p,n=count(b,cls(p,'suObList'))
    rows=[]
    for i in range(n):
        p,k=count(b,cls(p,'moLogs_c') if i==0 else tag(p,0x8008))
        st=[]
        for j in range(k):
            p=cls(p,'moStamp_c') if i==j==0 else tag(p,0x800a)
            a=p; typ,_,_,sec=struct.unpack_from('<HHHI',b,p)
            p,action=string(b,p+10)
            assert typ in (0,1,2) and action==('Created','Modified','Deleted')[typ]
            st.append([a,typ,sec])
        ident=struct.unpack_from('<I',b,p)[0]
        p,name=string(b,p+4)
        rows.append((ident,name,st))
    assert len({(i,n) for i,n,*_ in rows})==len(rows)
    return p,rows

def native_faces(r):
    N={i:(t,v) for i,t,v in r['native']}
    bn,b=next((i,v)for i,(t,v)in N.items() if t=='BODY')
    assert b['body_type']==1
    def chain(h,cl,link):
        got=[]
        while h:
            assert h not in got and N[h][0]==cl
            got.append(h);h=N[h][1][link]
        return got
    R=chain(b['region'],'REGION','next')
    S=set()
    for i in R:
        v=N[i][1]; assert v['body']==bn
        S.update(chain(v['shell'],'SHELL','next'))
    F=set(); back=set(); front=set()
    for j in S:
        v=N[j][1]
        assert v['region'] in R and v['body'] in (0,bn)
        for key,nextKey,ownerKey,out in (('face','next','shell',back),('front_face','next_front','front_shell',front)):
            uses=chain(v[key],'FACE',nextKey)
            assert all(N[i][1][ownerKey]==j for i in uses) and out.isdisjoint(uses)
            out.update(uses)
    F=back|front
    assert F==back==front
    assert F=={i for i,(k,v)in N.items() if k=='FACE'}
    out=[]
    for i,(t,v) in N.items():
        if t!='ATTRIBUTE':continue
        d=N.get(v['definition'],('',{}))[1]
        k=N.get(d.get('identifier'),('',{}))[1].get('string')
        if k!='FACE_ID_2001' or v['owner'] not in F:continue
        owner=v['owner']
        assert len(v['fields'])==4 and v['fields'][:2]==[0,0]
        j=v['fields'][2];typ,vals=N[j];assert typ=='INT_VALUES'
        out.append((owner,i,j,vals['values']))
    return bn,sorted(F),sorted(out)

def apply(h,r,q):
    h0,i,c,a,z,l,k,n,_=q
    raw,head,cmgr,mh=map(lambda s:base64.b64decode(r[s]),('stream','header','cmgr','manager'))
    assert h==h0 and len(raw)==n and (i,r['partName'])==(r['ordinary'][0][0],r['ordinary'][1][1])
    ex=r['number']
    m=manager(cmgr); rr=[]
    if c==3400:
        rr,stop=headers(mh,c); m0,=m
        row,=rr
        assert row[3]==1 and row[4]==m0[3]==ex and row[6]==m0[4] and stop==len(mh)
    else:
        hdr=declare('dmConfigMgrHeader_c')+bytes([1,0])+declare('dmConfigHeader_c')
        assert mh.startswith(hdr) and len(hdr)==49 and struct.unpack_from('<I',mh,49)[0]==1
        p,name=string(mh,53)
        assert struct.unpack_from('<I',mh,p)[0]==ex and (ex,name)==tuple(m[0][3:5]) and len(m)==1
    p,logs=log_rows(head)
    log_index={(i,n):t for i,n,t in logs}
    keywords={}
    if r['kw']:
        k0=ET.fromstring(base64.b64decode(r['kw']));assert k0.tag=='Keywords'
        keywords={v.get('Name'):v.get('Type') for v in k0.iter('Feature')}
    nodeTag=pair_tag(raw)
    face_body,faces,native=native_faces(r)
    shape=Counter(len(row[3]) for row in native)
    hit=[]
    for v,o,ident,name in candidates(raw,nodeTag):
        if not a<=v<o<=z or (ident,name) not in log_index:
            continue
        p0,d=next(((v-len(d),k) for k,d in DECLS.items()
                  if v-len(d)>=a and raw[v-len(d):v]==d),(None,None))
        decl=TYPE.get(d)
        nameEnd,_=string(raw,v+2)
        assert o==nameEnd+12 and raw[v+2:v+5]==b'\xff\xfe\xff'
        create=[s for s in log_index[ident,name] if s[1]==0]
        bitTests=[]
        for shift in SHIFT:
            bitTests.append(struct.unpack_from('<I',raw,o-4+shift)[0]==ident)
        exact=[[f,att,iv,nf[0],nf[-1]] for f,att,iv,nf in native
               if len(nf)==5 and (nf[0],nf[3])==({'revolution':74,'chamfer':72}.get(decl),0)
               and nf[1]==ident and nf[-1]>0 and any(sec==nf[2] for _,_,sec in create)]
        rejects={str(sh):sum(1 for *_,nf in native
                 if len(nf)==5 and nf[1]==ident and any(sec+sh==nf[2] for _,_,sec in create))
                 for sh in (-1,1)}
        hit.append({'startClass':p0,'literalClass':d,'nodeTag':v,'nameEnd':nameEnd,
               'idAt':o-4,'id':ident,'classKind':decl,
               'isKeywordType':keywords.get(name) in ({'旋转'} if decl=='revolution' else {'倒角'} if decl=='chamfer' else set()),
               'eventOffsets':[j for j,_,_ in log_index[ident,name]],
               'idShiftMatches':sum(bitTests),'stampShiftMatches':rejects,
               'native':exact})
    return dict(sha=h,config=ex,code=c,stream=i,sourceHashes=r['s'],manager=(len(m),len(rr)),directories=r['directories'],
                logCount=len(logs),nativeBody=face_body,nativeFaceCount=len(faces),
                nativeFaceNamingShapes=shape,hits=hit)

want={r[0]:r for r in json.loads(scope.read_text())['rows']}
out=[]
for line in sys.stdin:
    h,r=json.loads(line);out.append(apply(h,r,want.pop(h)))
assert not want
print(json.dumps(sorted(out,key=lambda r:r['sha']),separators=(',',':'),sort_keys=True))
