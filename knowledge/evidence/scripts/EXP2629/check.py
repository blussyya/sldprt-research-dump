"""Check invariant zero runs in the bounded CMgr post-stamp metadata packet."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
P=(S/f'EXP1240/{mode}-clock-prefix.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'67d2f032dab6f1aca1404be10f3c1772df589305cbe9d568dd95ff3704f5dab6','net':'f5e94438822aae5ad2865cdf76da9e58e9f9726fdd61461802450d5fd6fe9c73'}[mode]
O0=lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())
assert sha256(O0).hexdigest()=='a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c'
O=set(json.loads(O0));W=collections.defaultdict(list)
for r in json.loads(lzma.decompress(P))['rows']:
    if r['stampMatches'] and r['detailMatches'] and(mode=='original'or r['file']not in O):W[r['file']].append(r)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
EMPTY=bytes.fromhex('fffeff00')
C=collections.Counter();by=collections.Counter();nonzero=collections.Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,rr,H0=json.loads(line);source=W.pop(h)
    i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
    j,name,v=next(r for r in rr if r[1].endswith('CMgrHdr2'));H=base64.b64decode(v)
    names=manager(b);head={r[4]:r for r in headers(H,c)[0]};used=set()
    C['files']+=1
    for s in source:
        assert s['code']==c and s['stream']==i
        a=s['stampAt']+4;z=a+144
        C['contexts']+=1
        past=[r for r in names if r[2]<=s['detailStart']]
        if not past:refused.append([h,i,c,a,'noEarlierName']);continue
        u=past[-1];cfg=u[3];H1=head.get(cfg)
        stop=next((r[0]for r in names if r[0]>u[0]),len(b))
        if H1 is None or H1[6]!=u[4]or z+8>stop or cfg in used:
            refused.append([h,i,c,a,'nameOrBoundRefusal']);continue
        end,txt=string(b,s['detailStart'])
        ts,_=string(H,H1[0]+4)
        ts,_=string(H,ts+8)
        ts,_=string(H,ts+8)
        te,detail=string(H,ts)
        assert te==H1[1]and end==s['detailEnd']and a==end+8
        if txt!=detail or struct.unpack_from('<I',b,a-4)[0]!=H1[5]or b[z:z+8]!=EMPTY*2:
            refused.append([h,i,c,a,'rawBoundRefusal']);continue
        used.add(cfg)
        packet=b[a:z];assert len(packet)==144
        positions=[p for p,x in enumerate(packet)if x]
        nonzero.update(positions);C['guarded']+=1;by[c]+=1
        plain=packet==bytes(100)+b'\x01'+bytes(43)
        C['zeroExcept100']+=plain
        if plain:
            C['patternShiftTests']+=4;C['patternShiftMatches']+=sum(b[a+d:z+d]==packet for d in(-4,-2,2,4))
        C['shiftedEndTests']+=4;C['shiftedEnds']+=sum(b[z+d:z+d+8]==EMPTY*2 for d in(-4,-2,2,4))
        rows.append([h,i,c,len(b),sha256(b).hexdigest(),a,z,sha256(packet).hexdigest(),positions,plain])
assert proc.wait()==0 and not W
runs=[];p=0
while p<144:
    if nonzero[p]:p+=1;continue
    q=p+1
    while q<144 and not nonzero[q]:q+=1
    runs.append([p,q]);p=q
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows),refused=sorted(refused),nonzeroPositions=nonzero,invariantZeroRuns=runs),sort_keys=True,separators=(',',':')))
