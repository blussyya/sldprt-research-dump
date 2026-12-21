from pathlib import Path
from struct import unpack_from,error
from hashlib import sha256
from collections import Counter,defaultdict
import base64,json,re,sys
sys.dont_write_bytecode=True
S=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(S/'EXP210')]
from header_logs import declare,count,string,read
from names import pair_tag,candidates
def header(b):
    def take(p,n,k=1):
        x=declare(n,k);assert b.startswith(x,p)
        return p+len(x)
    def short(p,n):
        assert unpack_from('<H',b,p)==(n,)
        return p+2
    p=take(0,'moHeader_c')
    for j in range(2):
        p,n=count(b,take(p,'su_CStringArray',0)if j==0 else short(p,0x8003))
        assert n<10000
        for _ in range(n):p,_=string(b,p)
    p,n=count(b,take(p,'suObList'));assert n<10000
    rows={}
    for j in range(n):
        p,n2=count(b,take(p,'moLogs_c')if j==0 else short(p,0x8008));assert n2<10000
        stamps=[]
        for k in range(n2):
            p=take(p,'moStamp_c')if j==k==0 else short(p,0x800a)
            at=p
            flag,_,_,sec=unpack_from('<HHHI',b,at)
            p,label=string(b,p+10)
            assert flag in (0,1,2) and label==['Created','Modified','Deleted'][flag]
            stamps.append([at,flag,sec])
        ident=unpack_from('<I',b,p)[0];p,name=string(b,p+4)
        assert (ident,name)not in rows
        rows[ident,name]=stamps
    return p,rows
def classes(b):
    out=defaultdict(list)
    for m in re.finditer(rb'\xff\xff\x01\x00',b):
        a=m.start();n=unpack_from('<H',b,a+4)[0];e=a+6+n
        if n>120 or e>len(b):continue
        name=b[a+6:e]
        if re.fullmatch(rb'[A-Za-z_][A-Za-z0-9_]*_c',name):
            out[e].append([a,name.decode('ascii')])
    return out
rows=[]; T=Counter()
for l in sys.stdin:
    d=json.loads(l);assert d['h'] and d['i']==0 and d['c']==3400
    b,h=map(base64.b64decode,(d['config'],d['head']))
    p,logs=header(h)
    full=False
    try:
        _,q,vals,_=read(h,3400)
        assert p==q and logs=={(i,n):[[a,e,s]for a,e,H,U,s,L in v]for i,n,v in vals}
        full=True
    except (AssertionError,IndexError,UnicodeError,error):pass
    tag=pair_tag(b);fences=classes(b)
    evidence=[];C=Counter()
    widths=Counter(len(x[-1]) for x in d['faces']); C['nativeNamedFaces']=len(d['faces'])
    C['nativeNamesWithOwnedFace']=sum(x[2]is not None for x in d['faces'])
    unique=set()
    C['typedLogs']=len(logs); C['litSchema1Classes']=sum(map(len,fences.values()))
    for a,z,i,name in candidates(b,tag):
        own=fences[a]
        if not own:continue
        assert len(own)==1
        loc,cl=own[0]
        C['literalNamedRecords']+=1
        at=[a,z]
        stamps=logs.get((i,name))
        if not stamps:
            C['noExactLog']+=1;continue
        C['exactLog']+=1
        ss=[(at,sec)for at,k,sec in stamps if k==0]
        if len(ss)!=1:
            C['missingOrMultipleCreated']+=1;continue
        log,pos=ss[0]
        nat=[]; shifted=Counter()
        otherSeconds={s for _,kind,s in stamps if kind!=0 and s!=pos}
        if any(kind!=0 and s==pos for _,kind,s in stamps):C['alternateEventTiesCreatedSecond']+=1
        for f,node,body,attr,raw,w in d['faces']:
            if body is None:continue
            if len(w)!=5 or w[3]!=0:
                C['nativeNonStrictAlternative']+=int(len(w)>=3 and w[1]==i and (w[2]&0xffffffff)==pos)
                continue
            typ,fi,stamp,_,leaf=w
            if fi!=i:continue
            if (stamp&0xffffffff) in otherSeconds:C['distinctNonCreateSecondMatches']+=1
            if (stamp&0xffffffff)!=pos:
                C['nameIDWrongSecond']+=1;continue
            C['exactOwnedFiveWord']+=1
            unique.add(f)
            nat.append([f,body,attr,typ,leaf,raw])
        for x in (-4,-2,2,4):
            for f,node,body,attr,raw,w in d['faces']:
                if body is not None and len(w)==5 and w[3]==0 and int.from_bytes(h[log+6+x:log+10+x],'little')==w[2]&0xffffffff and w[1]==i:
                    shifted['date']+=1
                if body is not None and len(w)==5 and w[3]==0 and int.from_bytes(b[z-4+x:z+x],'little')==w[1] and w[2]&0xffffffff==pos:
                    shifted['identifier']+=1
        tied=any(kind!=0 and sec==pos for _,kind,sec in stamps)
        if nat:
            C['literalRecordWithNative']+=1
            C['joinedLiteralEventSecondTies']+=tied
            C['joinedFaceEventSecondTies']+=len(nat)*tied
        evidence.append([loc,a,z,i,cl,log,nat,dict(shifted),tied])
    C['distinctOwnedFiveWordFaces']=len(unique); T.update(C)
    rows.append(dict(h=d['h'],config=d['i'],save=d['c'],cfgDigest=sha256(b).hexdigest(),headerDigest=sha256(h).hexdigest(),
         streamDigest=d['sd'],expandedDigest=d['ns'],strictExp210=full,counts=C,faceWidths=widths,joins=evidence))
assert len(rows)==10
print(json.dumps(dict(counts=T,files=sorted(rows,key=lambda r:r['h'])),sort_keys=True,separators=(',',':')))
