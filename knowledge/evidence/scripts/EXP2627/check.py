"""Check the old post-log word and direct external-object lead against modern framing."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read,declare,count,string,EVENT,EPOCH
mode=sys.argv[4]
paths=(2575,2618)
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/original.json.xz').read_bytes()for n in paths]
assert tuple(sha256(b).hexdigest()for b in P)==('694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','c1b604bdddf9d2e8eb26c5172478841e566586ff0ef1b86d3ccc15a7ee7d2528')
A,E=[json.loads(lzma.decompress(b))for b in P];W={r[0]:r for r in A['rows']}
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

C=collections.Counter();rows=[];direct=[];bad=[];by=collections.Counter();shifts=collections.Counter()
L=declare('moExtObjectList_c');EXT=declare('moExtObject_c')
OLD_LEAD=bytes.fromhex('0000bf000000')
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Header'if mode=='original'else'Header2'));b=base64.b64decode(v)
    C['streams']+=1
    try:end,spans,tot,stamps,strings=prefix(b,c)
    except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
        C['prefixRefused']+=1;continue
    C['prefixRead']+=1
    if mode=='original':
        r=W.pop(h);assert r[:6]==[h,c,i,len(b),sha256(b).hexdigest(),end]and r[-1]==spans
        assert any(x[:3]==[h,i,c]and x[5:7]==[end,end+4]for x in E['timeRows'])
        hasDirect=b.startswith(EXT,end+14);hasList=b.startswith(L,end+8)
    else:
        try:p0,logEnd,logs,rs=read(b,c)
        except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
            C['modernFullRefused']+=1;continue
        assert logEnd==end;C['modernFullRead']+=1
        assert [end,end+8,'afterLogWordsUnknown'] in rs
        hasDirect=[end+8,end+14,'beforeExternalObjectUnknown'] in rs
        hasList=b.startswith(L,end+8)
        assert hasDirect!=hasList
        if hasDirect:assert b.startswith(EXT,end+14)
    a=end+4;z=end+8;assert z<=len(b)
    word=struct.unpack_from('<I',b,a)[0]
    C['secondWords']+=1;C['nonzeroUpper16Zero']+=0<word<0x10000
    if not 0<word<0x10000:bad.append([h,i,c,a,z,'secondWordShape'])
    if mode=='original':rows.append([h,i,c,len(b),sha256(b).hexdigest(),end,[a,z],0<word<0x10000,'direct'if hasDirect else 'list'if hasList else 'noExternalFence'])
    if hasDirect:
        C['directLead']+=1;p=z;q=z+6
        lead=b[p:q]
        # Only retain a digest of the six-byte framed lead, not its words.
        dg=sha256(lead).hexdigest()
        matches=[dx for dx in(-4,-2,2,4)if b[p+dx:q+dx]==lead]
        C['directShiftTests']+=4;shifts.update(str(dx)for dx in matches)
        by[dg]+=1
        if lead==OLD_LEAD:
            C['directLeadExactOldPattern']+=1
            C['exactOldPatternShiftTests']+=4
            C['exactOldPatternShiftMatches']+=len(matches)
            direct.append([h,i,c,len(b),sha256(b).hexdigest(),p,q,dg,matches])
assert proc.wait()==0 and(mode=='net'or not W)
print(json.dumps(dict(counts=C,rows=sorted(rows),direct=sorted(direct),distinctDirectLeadDigests=len(by),shifted=shifts,refused=sorted(bad)),sort_keys=True,separators=(',',':')))
