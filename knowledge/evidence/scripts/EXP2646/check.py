"""Check fixed opaque bytes between independently bounded CMgr prefix zero bands."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2611/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'4b06b4420d9e1978b074a7b032a41cc6568d273dd82837c48bc509a8ccd5957d','net':'6cf723e203d6599b668a02bdc52db2a44435452cfaae7abf857a1f0d529c8d42'}[mode]
W=collections.defaultdict(list);G=collections.defaultdict(list)
for h,i,c,n,hs,a,z,x,y,k in json.loads(lzma.decompress(P))['rows']:
    G[h,i,c,n,hs,a,z,k].append((x,y))
for (h,i,c,n,hs,a,z,k),ranges in G.items():
    assert z-a==18 and len(ranges)==2
    W[h].append([i,c,n,hs,a,z,k,sorted(ranges)])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];shift=collections.Counter();groups=collections.defaultdict(set);masked=collections.defaultdict(set)
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
    assert b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')
    for ii,cc,n,hs,a,z,k,ranges in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
        assert all(b[u:v]==bytes(v-u)and b[u-1]!=0 and b[v]!=0 for u,v in ranges)
        if k=='first':
            assert a==26 and z==44 and b[z:z+4]==bytes.fromhex('fffeff00')and string(b,z)==(z+4,'')
            assert H and int.from_bytes(b[79:83],'little')==H[0][0]
            fields=[(a+9,a+14)]
        else:
            assert k=='second'and b[a-4:a]==bytes.fromhex('fffeff00')and string(b,a-4)==(a,'')and b[z:z+14]==bytes(14)
            fields=[(a,a+3),(a+6,a+14),(a+16,a+18)]
        raw=b[a:z];d=sha256(raw).hexdigest();m=sha256(raw[:5]+raw[6:]if k=='second'else raw).hexdigest()
        C[k+'Windows']+=1;groups[k].add(d);masked[k].add(m)
        for dx in(-4,-2,2,4):
            C[k+'ShiftTests']+=1
            v=b[a+dx:z+dx];shift[k,dx]+=sha256(v[:5]+v[6:]if k=='second'else v).hexdigest()==m
        rows.append([h,i,c,n,hs,k,a,z,d,m,[list(r)for r in fields]])
assert proc.wait()==0 and not W
assert len(groups['first'])==1 and len(groups['second'])==2 and all(len(v)==1 for v in masked.values())
print(json.dumps(dict(counts=C,completeHashes={k:sorted(v)for k,v in groups.items()},maskedHashes={k:sorted(v)for k,v in masked.items()},shifted=[[k,d,n]for(k,d),n in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
