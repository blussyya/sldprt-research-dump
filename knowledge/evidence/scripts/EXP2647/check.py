"""Check bounded metadata bytes between corroborated History words in CMgr roots."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    lines=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        lines.append(l.strip())
    P,Q=[base64.b64decode(v)for v in json.loads(''.join(lines))]
else:
    P=(S/f'EXP2521/{mode}.json.xz').read_bytes();Q=(S/f'EXP2558/{mode}.json.xz').read_bytes()
assert(sha256(P).hexdigest(),sha256(Q).hexdigest())=={'original':('4eea7d1801dc5060979e0f0929916f1ffed23c805c3bb6f098a4df2dfa397c37','faf567bec47de77bd92bf3ba891eeb10c020cf9eecdea22720599f7559ecaa1a'),'net':('e133ed80c3c5823de0e6b81ca063e33dbb6089364d26b9d3cd940d8d2ad2d6da','97363e864aba86da2b5dc2f110da68146668da976fe5ac9821af864b7faf10ae')}[mode]
W=collections.defaultdict(list)
for h,i,c,z,hs,hh,cfg,order,t,ver,build,*_ in json.loads(lzma.decompress(P))['rows']:
    if build:W[h].append([i,c,z,hs,hh,'clock'])
for h,c,i,a,z,fields in json.loads(lzma.decompress(Q))['rows']:
    if any(k=='historyFirstBuildDay'for u,v,k in fields):W[h].append([i,c,z,None,None,'noClock'])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];groups=collections.defaultdict(collections.Counter);zeros=collections.defaultdict(list);shift=collections.Counter()
def u32(b,a):return int.from_bytes(b[a:a+4],'little')
def bands(v):
    out=[]
    for i,f in enumerate(v):
        if not f:continue
        if out and out[-1][1]==i:out[-1][1]+=1
        else:out.append([i,i+1])
    return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line);d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr'];j,hb=d['History']
    assert H and b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')
    for ii,cc,z,hs,hh,k in W.pop(h):
        assert(i,c)==(ii,cc)and (hs is None or sha256(b).hexdigest()==hs)and(hh is None or sha256(hb).hexdigest()==hh)
        assert u32(b,z-68)==H[0][0]and u32(b,z-56)==H[0][3] and H[0][3]and b[z-50:z-46]==bytes.fromhex('fffeff00')and string(b,z-50)==(z-46,'')
        C[k+'Rows']+=1
        fields=[]
        for kind,a,e in [('between',z-64,z-56),('afterDay',z-52,z-50)]:
            raw=b[a:e];assert raw==bytes(e-a);g=(k,kind);sha=sha256(raw).hexdigest();groups[g][sha]+=1;zeros[g].append([v==0 for v in raw])
            fields.append([a,e,kind,sha,bands([v==0 for v in raw])])
            for dx in(-4,-2,2,4):
                C['shiftTests']+=1;shift[k,kind,dx]+=b[a+dx:e+dx]==raw
        for dx in(-4,-2,2,4):
            C['pairedShiftTests']+=1;shift[k,'paired',dx]+=b[z-64+dx:z-56+dx]==bytes(8)and b[z-52+dx:z-50+dx]==bytes(2)
        rows.append([h,i,c,len(b),sha256(b).hexdigest(),z,k,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,groups=[[k,t,sorted(g.items()),bands([all(v[i]for v in zeros[k,t])for i in range(len(zeros[k,t][0]))])]for(k,t),g in sorted(groups.items())],shifted=[[k,t,d,n]for(k,t,d),n in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
