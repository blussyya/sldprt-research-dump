"""Check bounded counted strings and fixed bytes between CMgr document pairs."""
import datetime,sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2651/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'f1355ac51a4f7dfc27d158a7398f2f719f48d263658aa1fb8709e7314bfaaf6a','net':'70d8f91ffe9c54143f79bb0fba92687ebd8d8dc79cb633c16149cf83aebf7ec2'}[mode]
W=collections.defaultdict(list)
for row in json.loads(lzma.decompress(P))['rows']:W[row[0]].append(row)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];by=collections.Counter();allWidths=collections.Counter();shift=collections.Counter()
spec={40:(18,8,[(0,2),(7,14),(15,18),(26,34)]),44:(18,8,[(0,1),(6,14),(15,18),(26,34),(38,42)]),49:(17,18,[(0,1),(6,13),(14,17),(36,43)])}
CS=bytes.fromhex('fffeff')
def verify(v,w):
    a,n,bands=spec[w]
    return len(v)==w and all(v[x:y]==bytes(y-x)for x,y in bands)and v[a:a+3]==CS and v[a+3]==(n-4)//2 and v[-1]==128
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v);n=len(b);hs=sha256(b).hexdigest()
    pairs=[]
    for row in W.pop(h):
        hh,ii,cc,nn,hhsh,a,z,items=row
        assert(h,i,c,n,hs)==(hh,ii,cc,nn,hhsh)
        pairs+=items
    pairs.sort()
    for (s,e,end,same,fields),(s1,e1,end1,same1,fields1) in zip(pairs,pairs[1:]):
        w=s1-end;assert w>0;allWidths[w]+=1;C['adjacentRuns']+=1
        if w not in spec:continue
        assert all(string(b,x)[0]==y for x,y,empty in fields+fields1)
        v=b[end:s1];assert verify(v,w)
        a,n2,bands=spec[w];u,t=string(b,end+a);assert u==end+a+n2 and t
        C['selectedPairs']+=1;C['countedStrings']+=1;C['countedStringBytes']+=n2;C['zeroBandBytes']+=sum(y-x for x,y in bands);C['terminalFixedBytes']+=1
        by[c,w]+=1
        for dx in(-4,-2,2,4):
            C['shiftTests']+=1;shift[w,dx]+=verify(b[end+dx:s1+dx],w)
        ranges=sorted([(end+a,end+a+n2,'countedStringUnknown')]+[(end+x,end+y,'fixedZeroBand')for x,y in bands]+[(s1-1,s1,'fixedTerminalByteUnknown')])
        assert all(u[1]<=v[0]for u,v in zip(ranges,ranges[1:]))
        rows.append([h,i,c,n,hs,s,end,s1,ranges])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,bySaveCode=[[c,w,n]for(c,w),n in sorted(by.items())],widths=allWidths,shifted=[[w,d,n]for(w,d),n in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
