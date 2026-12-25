"""Check bounded metadata suffix strings between already verified document pairs."""
import sys,json,lzma,base64,subprocess,collections,struct
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2643/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'88cb258e50134f87aeecc40256143caa37feb91d11879059d5f3b1cf9fce6b3a','net':'80fcd15c73e670f480d3443a0093d7e6e4a404fb7be4f38aff21aadc34ac76f3'}[mode]
D=json.loads(lzma.decompress(P));W={r[0]:r[1:]for r in D['rows']}
O=collections.defaultdict(list)
for h,i,c,n,hs,s,x,y,lo,hi,e,form in D['opaque']:
    assert form==[True,True,'030000']and e==hi+3
    O[h].append([i,c,n,hs,s,x,y,lo,hi])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','Header2').replace('CMgr$/i','Header2$/i')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();widths=collections.Counter();zeros=collections.defaultdict(list);prefixZeros=collections.defaultdict(list);maskShift=collections.Counter()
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
    for f,g in zip(allPairs,allPairs[1:]):
        s,x,y,lo,hi,kind=f;z=g[0];C['adjacentPairs']+=1
        if b[hi:hi+3]not in(bytes.fromhex('020000'),bytes.fromhex('030000'),bytes.fromhex('050000'),bytes.fromhex('030001')):
            refused.append([h,i,c,s,z,'trailer']);continue
        start=hi+7;q=start;fields=[];count=0 if c<=8000 else 1 if c==9000 else 2 if c<=12000 else 3
        for j in range(count):
            e=extent(b,q,z)
            if e is None:break
            fields.append([q,e,'inline']);q=e
        if len(fields)!=count:
            refused.append([h,i,c,s,z,'inline']);continue
        a=q+17+(c>=14000);end=extent(b,a,z)
        if end is None:
            refused.append([h,i,c,s,z,'final']);continue
        fields.append([a,end,'final']);w=z-end
        C['suffixRead']+=1;widths[w]+=1;C['inlineStrings']+=count;C['finalStrings']+=1
        C['inlineNonempty']+=sum(v-u>4 for u,v,k in fields if k=='inline')
        C['finalNonempty']+=end-a>4
        for u,v,k in fields:
            assert string(b,u)[0]==v
            for dx in(-4,-2,2,4):
                C['stringShiftTests']+=1;shift[k,dx]+=extent(b,u+dx,z)==v
        zeros[w].append([v==0 for v in b[end:z]])
        prefixZeros['lead',4].append([v==0 for v in b[hi+3:hi+7]])
        prefixZeros['middle',a-q].append([v==0 for v in b[q:a]])
        masks={17:[(0,1),(5,9),(10,17)],18:[(0,2),(6,10),(11,14),(15,18)]}[a-q]
        tails={12:[(5,8)],16:[(5,8),(14,16)]}[w]
        mb=[[q+u,q+v,'middleZero']for u,v in masks];tb=[[end+u,end+v,'tailZero']for u,v in tails]
        assert all(b[u:v]==bytes(v-u)for u,v,k in mb+tb)
        assert all(f[1]<=g[0]for f,g in zip(sorted(fields+mb+tb),sorted(fields+mb+tb)[1:]))
        for dx in(-4,-2,2,4):
            C['maskShiftTests']+=1;maskShift[dx]+=all(b[u+dx:v+dx]==bytes(v-u)for u,v,k in mb+tb)
        rr=[[hi,hi+3,'trailer']]+[list(t)for t in sorted(fields+mb+tb)]
        rows.append([h,i,c,n,hs,s,hi,z,kind,rr,w])
assert proc.wait()==0 and not W and not O
print(json.dumps(dict(counts=C,widths=widths,zeroBands=[[w,bands([all(v[i]for v in zeros[w])for i in range(w)])]for w in sorted(zeros)],shifted=[[k,d,n]for(k,d),n in sorted(shift.items())],maskShifted=maskShift,prefixZeroBands=[[k,w,bands([all(v[i]for v in prefixZeros[k,w])for i in range(w)])]for k,w in sorted(prefixZeros)],rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
