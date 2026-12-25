"""Compare the complete metadata prefix before exact paired CMgr clocks."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2648/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'107b93d58f97925e8eeaaabdebe9e40c829e900970b13c5529f1d5d18f29a303','net':'fcbd1faa0cbd1b4ee21198fd37058748927914664e5f79d215cea2905b44a96e'}[mode]
W=collections.defaultdict(list)
for h,i,c,n,hs,a,z,p,t,ok,d in json.loads(lzma.decompress(P))['rows']:
    assert ok and z-a==18 and p+46==t
    W[h].append([i,c,n,hs,a,z,p,t,d])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];shift=collections.Counter();allMatch=collections.Counter();width=collections.Counter();maskShift=collections.Counter();refused=[]
def bands(v):
    out=[]
    for i,f in enumerate(v):
        if not f:continue
        if out and out[-1][1]==i:out[-1][1]+=1
        else:out.append([i,i+1])
    return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
    for ii,cc,n,hs,a,z,p,t,d in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
        early=a+46;assert early==z+28 and p+46==t and b[early:early+8]==b[t:t+8]
        assert b[a:z]==b[p:p+18]and sha256(b[p:p+18]).hexdigest()==d
        raw=b[a:early];peer=b[p:t];C['windows']+=1;C['fullMatch']+=raw==peer;C['full54Match']+=b[a:early+8]==b[p:t+8]
        C['maskedMatch']+=raw[:32]+raw[33:]==peer[:32]+peer[33:]
        if raw!=peer:refused.append([h,i,c,[j for j,(u,v)in enumerate(zip(raw,peer))if u!=v]])
        equal=[u==v for u,v in zip(raw,peer)];assert len(equal)==46
        for j,f in enumerate(equal):allMatch[j]+=f
        width[next((j for j,v in enumerate(equal)if not v),46)]+=1
        for dx in(-4,-2,2,4):
            C['shiftTests']+=1;shift[dx]+=b[p+dx:t+dx]==raw
            q=b[p+dx:t+dx];C['maskShiftTests']+=1;maskShift[dx]+=raw[:32]+raw[33:]==q[:32]+q[33:]
        rows.append([h,i,c,n,hs,a,early,p,t,bands(equal)])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,firstMismatch=width,commonBands=bands([allMatch[i]==C['windows']for i in range(46)]),matchCounts=[allMatch[i]for i in range(46)],shifted=shift,maskShifted=maskShift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
