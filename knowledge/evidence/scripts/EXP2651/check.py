"""Check release-dependent counted strings after paired CMgr document names."""
import datetime,sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2650/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'af40495c83141423191a635d88dc3d9d677bcc43580f4c48ee15f201ebba0ec7','net':'92477eeb97a60f93eeb71abc368927aeea470fe2e795284711187cf3d2d9774f'}[mode]
W=collections.defaultdict(list)
for row in json.loads(lzma.decompress(P))['rows']:W[row[0]].append(row)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];by=collections.Counter();shape=collections.Counter();shift=collections.Counter()
CS=bytes.fromhex('fffeff')
def utc(t):return int(datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())
def run(b,a):
    fields=[]
    while a+4<=len(b)and b[a:a+3]==CS and b[a+3]<255 and a+4+2*b[a+3]<=len(b)and len(fields)<8:
        e,t=string(b,a);assert e==a+4+2*b[a+3];fields.append([a,e,not t]);a=e
    return fields
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v);n=len(b);hs=sha256(b).hexdigest()
    times={utc(t)for version,t,created,day in H if t}
    for row in W.pop(h):
        hh,ii,cc,nn,hhsh,a,z,ext,handle,items=row
        assert(h,i,c,n,hs)==(hh,ii,cc,nn,hhsh)
        out=[]
        for s,x,y,lo,hi,e,tag in items:
            assert b[hi:e]==bytes.fromhex('020000')and b[s:x]==b[y:lo]and b[x:x+3]==b[lo:lo+3]==CS
            assert string(b,x)[0]==y and string(b,lo)[0]==hi
            k=e+4;fields=run(b,k);expected=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
            assert len(fields)==expected
            C['pairs']+=1;C['strings']+=len(fields);C['emptyStrings']+=sum(f[2]for f in fields);C['nonemptyStrings']+=sum(not f[2]for f in fields)
            by[c,len(fields)]+=1;shape[''.join('E'if f[2]else'N'for f in fields)]+=1
            if not fields:continue
            C['nonemptyRuns']+=1;end=fields[-1][1];same=int.from_bytes(b[e:k],'little')in times
            C['historyExact']+=same
            for dx in(-4,-2,2,4):
                C['shiftTests']+=1;shift['run',dx]+=b[k+dx:end+dx]==b[k:end]
                if same:
                    C['historyShiftTests']+=1;shift['history',dx]+=int.from_bytes(b[e+dx:k+dx],'little')in times
            out.append([s,e,end,same,fields])
        if out:rows.append([h,i,c,n,hs,a,z,out])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,bySaveCode=[[c,w,n]for(c,w),n in sorted(by.items())],shapes=shape,shifted=[[k,d,n]for(k,d),n in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
