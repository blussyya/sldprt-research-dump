"""Test bounded empty Unicode string markers inside previously checked clock-tail windows."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import manager,headers,string
raw=(S/'EXP2076/proof.json').read_bytes()
assert sha256(raw).hexdigest()=='baa954fa9e4f82203e7ee4a9b3cddd9ccb8e94e0d808976f956c1b9c17d3cee4'
W=collections.defaultdict(list)
for g,h,i,c,a,z,first,_,_,shifts in json.loads(raw)['rows']:
    if g==mode:
        assert a+144==first and first+8<z and not shifts
        W[h].append([i,c,first+8,z])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();patterns=collections.Counter();offsets=collections.Counter();shift=collections.Counter();rows=[];prefixReference=None;full=collections.defaultdict(set);prefixShift=collections.Counter()
EMPTY=bytes.fromhex('fffeff00')
for line in proc.stdout:
    h,c,rr,H=json.loads(line);C['files']+=1
    d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr'];j,hb=d['CMgrHdr2']
    nodes=manager(b);hd,_=headers(hb,c);order=[r[0]for r in nodes]
    for ii,cc,a,z in W.pop(h):
        assert(i,c)==(ii,cc)and b[a-8:a]==EMPTY*2 and z in order
        m=order.index(z);assert m>0
        prev=nodes[m-1];assert prev[0]<a<z
        own=[r for r in hd if r[4]==prev[3]and r[6]==prev[4]];assert len(own)==1
        C['windows']+=1;C['windowBytes']+=z-a
        q=prev[1];qe,name=string(b,q);hq=own[0][0]+4;he,hname=string(hb,hq)
        assert name and name==hname and b[q:qe]==hb[hq:he]and qe<=a
        by[z-a]+=1
        assert z-a>=104
        prefix=b[a:a+104]
        assert sha256(prefix).hexdigest()=='94c3434e19dd554e1e8f8f3787ae692d97f00c8009e118ab04bd4a575d913730'
        if prefixReference is None:prefixReference=prefix
        assert prefix==prefixReference
        C['exactPrefix']+=1
        for dx in(-4,-2,2,4):
            C['prefixShiftTests']+=1;prefixShift[dx]+=b[a+dx:a+dx+104]==prefix
        full[z-a,sha256(b[a:z]).hexdigest()].add(h)
        found=[]
        for x in range(a,z-3):
            if b[x:x+4]!=EMPTY:continue
            end,t=string(b,x);assert end==x+4 and not t
            found.append(x-a);offsets[z-a,x-a]+=1;C['emptyFrames']+=1
            for dx in(-4,-2,2,4):
                C['shiftTests']+=1;shift[dx]+=b[x+dx:x+dx+4]==EMPTY
        assert all(x+4<=y for x,y in zip(found,found[1:]))
        patterns[z-a,tuple(found)]+=1
        rows.append([h,i,c,len(b),sha256(b).hexdigest(),a,z,found,sha256(b[a:z]).hexdigest()])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,widths=by,patterns=[[n,list(q),v]for(n,q),v in sorted(patterns.items())],offsets=[[n,x,v]for(n,x),v in sorted(offsets.items())],shifted=shift,prefixShifted=prefixShift,prefixNonzero=[j for j,x in enumerate(prefixReference)if x],fullPacketGroups=[[n,d,len(v)]for(n,d),v in sorted(full.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
