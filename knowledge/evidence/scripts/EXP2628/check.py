"""Compare the second Header2 post-log word with independent document metadata."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP210'));from header_logs import read
sys.path.insert(0,str(S/'EXP191'));from manager import headers
mode=sys.argv[4]
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=base64.b64decode(''.join(raw))
else:P=(S/f'EXP2620/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'d013a5a515d5354f6659d3d7752e28a60bdd7082236f9d1db7ba22541bfdf8df','net':'d338773c2633c62cef9934e6a5341c36c830ffda6dc4eabada343dfd67286fd4'}[mode]
D=json.loads(lzma.decompress(P));W={r[0]:r[1:]for r in D['rows']if r[3]=='Header2'}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Header2|ModelStamps|CMgrHdr2)|docProps\\/core\\.xml|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Header2$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null]),all.length])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();eligible=collections.Counter();matches=collections.Counter();compatible=collections.Counter();distinct=collections.defaultdict(set);shift=collections.Counter();rows=[];fail=collections.Counter()
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
for line in proc.stdout:
    h,c,rr,H,dirCount=json.loads(line)
    i,name,v=next(r for r in rr if r[1].endswith('Header2'));b=base64.b64decode(v)
    ii,cc,k,n,hs,end,*_=W.pop(h)
    assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
    p0,logEnd,logs,spans=read(b,c);assert logEnd==end and [end,end+8,'afterLogWordsUnknown']in spans
    a=end+4;word=u32(b,a);assert 0<word<65536;C['checkedHeaders']+=1
    sources={'directoryStreamCount':dirCount,'historyItemCount':len(H),'historyDistinctVersionCount':len({v[0]for v in H})}
    ms=[(j,base64.b64decode(v))for j,nn,v in rr if nn.rsplit('/',1)[-1]=='ModelStamps']
    if len(ms)==1 and len(ms[0][1])>=12:
        C['modelStampsReadable']+=1
        s=ms[0][1]
        for x in (0,4,8):
            value=u32(s,x);sources[f'modelStampsU32@{x}']=value;sources[f'modelStampsLow16@{x}']=value&65535;sources[f'modelStampsHigh16@{x}']=value>>16
    else:fail['noUniqueModelStamps']+=1
    cfg=[base64.b64decode(v)for j,nn,v in rr if nn.rsplit('/',1)[-1]=='CMgrHdr2']
    if len(cfg)==1:
        try:count0=len(headers(cfg[0],c)[0])
        except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):fail['configCountReadRefused']+=1
        else:sources['configurationHeaderCount']=count0;C['configCountReadable']+=1
    else:fail['noUniqueConfigHeader']+=1
    core=[base64.b64decode(v)for j,nn,v in rr if nn=='docProps/core.xml']
    if len(core)==1:
        try:root=ET.fromstring(core[0])
        except ET.ParseError:fail['coreXmlRefused']+=1
        else:
            v=[e.text for e in root if e.tag=='{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}revision'and e.text and e.text.isdecimal()]
            if len(v)==1:sources['coreXmlRevision']=int(v[0]);C['coreRevisionReadable']+=1
            else:fail['noUniqueNumericCoreRevision']+=1
    else:fail['noUniqueCoreXml']+=1
    hit=[]
    for k,val in sorted(sources.items()):
        eligible[k]+=1;compatible[k]+=0<val<65536
        if word!=val:continue
        matches[k]+=1;distinct[k].add(word);hit.append(k)
        for dx in(-4,-2,2,4):shift[k]+=u32(b,a+dx)==val
    if hit:rows.append([h,i,c,n,hs,a,a+4,hit])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,eligible=eligible,compatible=compatible,matches=matches,distinctMatchingValues={k:len(v)for k,v in distinct.items()},shiftedTargetMatches=shift,rows=sorted(rows),unavailable=fail),sort_keys=True,separators=(',',':')))
