"""Read the local class pair and later counted metadata strings in legacy Header."""
import sys,json,lzma,base64,subprocess,struct,collections,ntpath
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,declare,count,string,EVENT,EPOCH
mode=sys.argv[4]
paths=(2575,2576,2618)
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/original.json.xz').read_bytes()for n in paths]
assert tuple(sha256(b).hexdigest()for b in P)==('694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','be38585212414254859d29bd9fd20bcdef9d0faab9734acb4cd6a2734ad222de','c1b604bdddf9d2e8eb26c5172478841e566586ff0ef1b86d3ccc15a7ee7d2528')
A,B,E=[json.loads(lzma.decompress(b))for b in P]
W={r[0]:r for r in A['rows']};V={r[0]:r for r in B['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header|Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>net?/^(?:Contents\\/)?Header2$/i.test(x.name):/^(?:Contents\\/)?Header$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>x===mgr||/(?:^|\\/)History$/i.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),mode],stdout=subprocess.PIPE)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def prefix(b,code):
    p=0;spans=[];tot=collections.Counter();stamps=[];strings=[]
    def mark(a,z,k):
        assert 0<=a<z<=len(b) and (not spans or spans[-1][1]==a)
        spans.append([a,z,'legacyHeader.'+k])
        return z
    def cls(a,k,schema=1):
        d=declare(k,schema)
        assert b.startswith(d,a)
        return mark(a,a+len(d),'literalClassDeclaration')
    def tag(a,n):
        assert u16(b,a)==0x8000+n
        return mark(a,a+2,'localClassTagLE16')
    def cnt(a,k):
        z,n=count(b,a)
        assert 0<=n<=len(b)
        return mark(a,z,k),n
    def counted(a,k):
        z,t=string(b,a)
        # Preserve the independently read counted extent, not the string contents.
        strings.append([a,z])
        return mark(a,z,k),t
    p=cls(p,'moHeader_c')
    if code>=15000:
        assert struct.unpack_from('<I',b,p)[0]==1
        p=mark(p,p+4,'headerWordUnknown')
    old=b.startswith(declare('CStringArray',0),p)
    p=cls(p,'CStringArray'if old else 'su_CStringArray',0)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=counted(p,'arrayCString')
    tot['firstArrayStrings']+=n
    p=tag(p,3)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=counted(p,'arrayCString')
    tot['secondArrayStrings']+=n
    p,n=cnt(cls(p,'suObList'),'logCount')
    assert n>0
    for j in range(n):
        p=cls(p,'moLogs_c')if j==0 else tag(p,8)
        p,nst=cnt(p,'stampCount')
        for k in range(nst):
            p=cls(p,'moStamp_c')if j==k==0 else tag(p,10)
            a=p
            ev,_,_,sec=struct.unpack_from('<HHHI',b,p)
            p=mark(p,p+2,'eventCode')
            p=mark(p,p+4,'stampWordsUnknown')
            p=mark(p,p+4,'stampSeconds')
            p,what=counted(p,'eventCString')
            assert EVENT.get(what,-1)==ev and EPOCH[0]<=sec<EPOCH[1]
            stamps.append([a,sec])
        p=mark(p,p+4,'logWordUnknown')
        p,_=counted(p,'logNameCString')
    tot['logs']=n;tot['stamps']=len(stamps)
    tot['oldArrayClass']=int(old)
    return p,spans,tot,stamps,strings
def unicodeFrame(b,a):
    if a+4>len(b)or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    if z>len(b):return None
    try:r,t=string(b,a)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):return None
    return z if r==z and t else None

def allocation(b,spans):
    byName={};byIndex={};n=1;refs=0;decls=0
    for a,z,k in spans:
        if k.rsplit('.',1)[-1]in('literalClassDeclaration','classDeclaration'):
            assert b[a:a+2]==bytes.fromhex('ffff')and z-a==6+u16(b,a+4)
            name=b[a+6:z].decode('ascii');assert name not in byName
            byName[name]=n;byIndex[n]=name;n+=2;decls+=1
        elif k.rsplit('.',1)[-1]in('localClassTagLE16','classReference'):
            tag=u16(b,a);assert tag in(0x8003,0x8008,0x800a)and tag-0x8000 in byIndex
            name=byIndex[tag-0x8000]
            assert name in {0x8003:('CStringArray','su_CStringArray'),0x8008:('moLogs_c',),0x800a:('moStamp_c',)}[tag]
            n+=1;refs+=1
    return byName,decls,refs
def pairScan(b,start,names):
    if not {'moExtObject_c','moObjFileDef_c'}<=names.keys():return []
    t=struct.pack('<HH',0x8000+names['moExtObject_c'],0x8000+names['moObjFileDef_c'])
    return [a for a in range(start,len(b)-3)if b[a:a+4]==t]
C=collections.Counter();rows=[];refused=[];shifts=collections.Counter();alternatives=collections.Counter();pathPairs=[]
def pathPair(b,fs):
    (a,z),(p,q)=fs
    assert unicodeFrame(b,a)==z and unicodeFrame(b,p)==q
    first=b[a+4:z].decode('utf-16le');second=b[p+4:q].decode('utf-16le')
    stem=ntpath.splitext(ntpath.basename(second))[0]
    assert first and first.isprintable()and second.isprintable()and first==stem and ntpath.dirname(second) and ntpath.basename(first)==first
    return first,stem,second.casefold().endswith('.sldprt')
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Header'if mode=='original'else'Header2'));b=base64.b64decode(v)
    C['streams']+=1
    try:end,spans,tot,stamps,strings=prefix(b,c)
    except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
        C['prefixRefused']+=1;continue
    C['prefixRead']+=1
    if mode=='net':
        try:p0,logEnd,logs,rs=read(b,c)
        except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
            C['modernFullRefused']+=1;continue
        assert logEnd==end
        names,decls,refs=allocation(b,rs);C['modernFullRead']+=1;C['modernDeclarations']+=decls;C['modernTypedReferences']+=refs
        if not {'moExtObject_c','moObjFileDef_c'}<=names.keys():continue
        C['modernEligibleClassPairs']+=1
        hits=pairScan(b,p0,names);C['modernLaterAdjacentPairs']+=len(hits)
        C['modernPairWithCountedLead']+=sum(unicodeFrame(b,a+4)is not None for a in hits)
        if hits:rows.append([h,i,c,len(b),sha256(b).hexdigest(),p0,hits])
        continue
    r=W.pop(h);assert r[:6]==[h,c,i,len(b),sha256(b).hexdigest(),end]and r[-1]==spans
    d=V.get(h)
    if d is None:refused.append([h,i,c,'noLiteralExternalPair']);continue
    assert d[:6]==r[:6]
    later=d[-1];spansAll=spans+later
    oldFs=[(a,z)for a,z,k in later if k=='legacyHeader.externalOpaqueUnicodeCString'];assert len(oldFs)==2
    oldName,oldStem,oldPart=pathPair(b,oldFs);C['earlierExactStemPairs']+=1;C['earlierPartSuffix']+=oldPart
    pathPairs.append([h,i,c,oldFs,oldPart,'existingFraming'])
    names,decls,refs=allocation(b,spansAll);C['legacyEligibleClassPairs']+=1
    C['legacyDeclarations']+=decls;C['legacyTypedReferences']+=refs
    tagAt=next(z for a,z,k in reversed(later)if k=='legacyHeader.externalPostStringZeroWordUnknown')
    hits=pairScan(b,tagAt,names);C['legacyLaterAdjacentPairs']+=len(hits)
    if len(hits)!=1:refused.append([h,i,c,'notUniquePair',len(hits)]);continue
    a=hits[0];p=unicodeFrame(b,a+4);assert p is not None
    witness=[x for x in E['timeRows']if x[:3]==[h,i,c]and x[5:7]==[p,p+4]]
    assert len(witness)==1 and 'log'in witness[0][7]
    q=unicodeFrame(b,p+4);assert q is not None
    assert b[q:q+4]==bytes(4)
    newFs=[(a+4,p),(p+4,q)];newName,newStem,newPart=pathPair(b,newFs);assert newPart
    C['laterExactStemPairs']+=1;C['crossPairRejects']+=(oldName!=newStem)+(newName!=oldStem);assert oldName!=newStem and newName!=oldStem
    pathPairs.append([h,i,c,newFs,newPart,'newFraming'])
    # The earlier literal class pair and count-one list remain separate from this later pair.
    assert any(x[:3]==[h,i,c]and x[-2:]==[1,'list']for x in E['rows'])
    C['legacyBoundedPair']+=1;C['legacyStringBytes']+=p-a-4+q-p-4
    expected=struct.pack('<HH',0x8000+names['moExtObject_c'],0x8000+names['moObjFileDef_c'])
    for dx in(-4,-2,2,4):
        C['pairShiftTests']+=1;shifts['pair'+str(dx)]+=b[a+dx:a+dx+4]==expected
        for x,y in ((a+4,p),(p+4,q)):
            C['stringShiftTests']+=1;shifts['string'+str(dx)]+=unicodeFrame(b,x+dx)==y
    for dx in(-2,-1,1,2):
        for index,k in enumerate(('moExtObject_c','moObjFileDef_c')):
            C['indexControlTests']+=1;alternatives[str(dx)]+=u16(b,a+index*2)==0x8000+names[k]+dx
    rows.append([h,i,c,len(b),sha256(b).hexdigest(),end,decls,refs,[[a,a+2,names['moExtObject_c']],[a+2,a+4,names['moObjFileDef_c']]],[[a+4,p],[p+4,q]],[p,p+4],q])
assert proc.wait()==0 and(mode=='net'or not W)
print(json.dumps(dict(counts=C,rows=sorted(rows),refused=sorted(refused),shifted=shifts,wrongIndex=alternatives,pathPairs=sorted(pathPairs)),sort_keys=True,separators=(',',':')))
