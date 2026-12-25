"""Check the gap immediately before the first verified longer document pair."""
import sys,json,lzma,base64,subprocess,collections,struct
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    P,Q=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    P=(S/f'EXP2643/{mode}.json.xz').read_bytes();Q=(S/f'EXP2644/{mode}.json.xz').read_bytes()
assert sha256(Q).hexdigest()=={'original':'192562b9175edefd09db933628c64c1f1bf30c66867571df7e4acbc1c8a75751','net':'a9f5342327e0d91b8060ef89eb0708ceb5042830adb5bc5f63cb7fff27dae47a'}[mode]
F=collections.defaultdict(list)
for h,i,c,n,hs,s,hi,z,kind,fields,w in json.loads(lzma.decompress(Q))['rows']:
    end=next(v for u,v,k in fields if k=='final');assert z-end==w;F[h].append((i,c,n,hs,end,z))
assert sha256(P).hexdigest()=={'original':'88cb258e50134f87aeecc40256143caa37feb91d11879059d5f3b1cf9fce6b3a','net':'80fcd15c73e670f480d3443a0093d7e6e4a404fb7be4f38aff21aadc34ac76f3'}[mode]
D=json.loads(lzma.decompress(P));W={r[0]:r[1:]for r in D['rows']}
O=collections.defaultdict(list)
for h,i,c,n,hs,s,x,y,lo,hi,e,form in D['opaque']:
    assert form==[True,True,'030000']and e==hi+3
    O[h].append([i,c,n,hs,s,x,y,lo,hi])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','Header2').replace('CMgr$/i','Header2$/i')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();widths=collections.Counter();zeros=collections.defaultdict(list);maskShift=collections.Counter()
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
def bands(bits):
    out=[]
    for i,v in enumerate(bits):
        if not v:continue
        if out and out[-1][1]==i:out[-1][1]+=1
        else:out.append([i,i+1])
    return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Header2'));b=base64.b64decode(v)
    ii,cc,n,hs,stop,bound,end,ext,handle,pairs=W.pop(h);assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)
    allPairs=[[s,x,y,lo,hi,'paired']for s,x,y,lo,hi in pairs]
    for ii,cc,nn,hsh,s,x,y,lo,hi in O.pop(h,[]):
        assert(i,c,n,hs)==(ii,cc,nn,hsh);allPairs.append([s,x,y,lo,hi,'opaque'])
    allPairs.sort();assert all(r[4]<=q[0]for r,q in zip(allPairs,allPairs[1:]))
    tag=struct.pack('<HH',0x8000|ext,0x8000|handle);ht=tag[2:]
    for s,x,y,lo,hi,kind in allPairs:
        assert x==s+4 and lo==y+2 and b[s:x]==tag and b[y:lo]==ht and extent(b,x,y)==y and extent(b,lo,hi)==hi
    assert allPairs
    z=allPairs[0][0];assert stop<z<=bound
    raw=b[stop:z];w=z-stop
    C['windows']+=1;C['bytes']+=w;widths[w]+=1;zeros[w].append([v==0 for v in raw])
    for dx in(-4,-2,2,4):
        C['shiftTests']+=1;shift[w,dx]+=b[stop+dx:z+dx]==raw
    matches=[]
    for jj,cc,nn,hsh,a,e in F.pop(h,[]):
        assert(i,c,n,hs)==(jj,cc,nn,hsh)
        if e-a!=w:continue
        C['sameWidthPeer']+=1
        if b[a:e]==raw:matches.append([a,e]);C['exactPeer']+=1
    fields=[(4,8),(14,16)]if w==16 else[(5,8)]
    assert all(raw[u:v]==bytes(v-u)for u,v in fields)
    for dx in(-4,-2,2,4):
        C['maskShiftTests']+=1;maskShift[w,dx]+=all(b[stop+u+dx:stop+v+dx]==bytes(v-u)for u,v in fields)
    rows.append([h,i,c,n,hs,stop,z,w,sha256(raw).hexdigest(),[list(t)for t in fields],matches])
assert proc.wait()==0 and not W and not O and not F
print(json.dumps(dict(counts=C,widths=widths,zeroBands=[[w,bands([all(v[i]for v in zeros[w])for i in range(w)])]for w in sorted(zeros)],shifted=[[w,d,n]for(w,d),n in sorted(shift.items())],maskShifted=[[w,d,n]for(w,d),n in sorted(maskShift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
