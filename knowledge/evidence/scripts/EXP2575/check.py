"""Read the standalone legacy Header archive's counted string arrays and log list."""
import argparse,base64,collections,json,lzma,re,struct,subprocess,sys,hashlib
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP210'))
from header_logs import read,declare,count,string,EVENT,EPOCH
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==3963\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
R={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header|Header2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header$/i.test(x.name))??(net?all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name)):null);\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"

proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];mapped=collections.Counter();refused=[];byCode=collections.Counter()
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
for line in proc.stdout:
    h,c,rr,H=json.loads(line)
    if p.mode=='net' and h in orig:continue
    i,n,v=next(r for r in rr if r[1].endswith('Header') or r[1].endswith('Header2'))
    b=base64.b64decode(v)
    legacy=n.endswith('Header')
    C['streams']+=1
    if p.mode=='original':
        assert legacy and R.pop((h,i))==(c,0,len(b),len(b))
    try:
        end,spans,tot,stamps,strings=prefix(b,c)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
        C['prefixRefused']+=1;refused.append([h,c,i,'legacy'if legacy else 'modern','prefix'])
        continue
    C['legacyPrefix'if legacy else 'modernPrefix']+=1
    C.update(tot);byCode[c]+=1
    if not legacy:
        try:other=read(b,c)
        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
            C['modernIndependentReaderRefused']+=1
        else:
            assert end==other[1]
            C['modernIndependentLogEnd']+=1
        continue
    from datetime import datetime
    saved={int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,created,day in H if t}
    C['historyComparableStamps']+=len(stamps)if saved else 0
    C['historyExactStamps']+=sum(t in saved for a,t in stamps)
    for a,z,k in spans:mapped[k]+=z-a
    # Check shifted literal starts and the declared string-array/list boundary.
    for a,z,k in spans:
        if k=='legacyHeader.literalClassDeclaration':
            for d in(-4,-2,2,4):
                if a+d>=0:
                    C['literalShiftTests']+=1;C['literalShiftMatches']+=b[a+d:z+d]==b[a:z]
    rows.append([h,c,i,len(b),hashlib.sha256(b).hexdigest(),end,dict(tot),spans])
assert proc.wait()==0 and (p.mode=='net' or not R)
print(json.dumps(dict(counts=C,mapped=mapped,byCode=byCode,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
