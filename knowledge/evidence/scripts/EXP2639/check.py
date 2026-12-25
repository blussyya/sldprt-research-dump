"""Check immediate literal external-document path pairs against simple Header2 strings."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2564/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'df3b346dbf29b9fe27efa4f1b729e6b4c7eced4de2b6f50492bb58bffc37d9c2','net':'a4a571b533991a164d4d780cd38803468b13f79c7dd30472ce51fe4c1095486d'}[mode]
W=collections.defaultdict(list)
for h,c,i,a,lo,hi,bound,fields in json.loads(lzma.decompress(P))['rows']:
    assert lo==a+2 and hi+3==bound
    W[h].append([c,i,a,lo,hi,bound])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','CMgr|Header2')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter()
def basename(t):return t.replace('\\','/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt')
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
def high(b,a):return a>=0 and a+2<=len(b)and 0x8000<=int.from_bytes(b[a:a+2],'little')<0xffff
def decl(t):return bytes.fromhex('ffff0100')+len(t).to_bytes(2,'little')+t.encode('ascii')
EXT=decl('moExtObject_c');HANDLE=decl('moCStringHandle_c')
def endsAt(b,e):
    out=[]
    for a in range(max(len(EXT)+2,e-512),e-3):
        p=a-2 if high(b,a-2)else a-len(HANDLE) if b[a-len(HANDLE):a]==HANDLE else -1
        if p<len(EXT)or b[p-len(EXT):p]!=EXT or extent(b,a,e)!=e:continue
        try:z,t=string(b,a)
        except (AssertionError,IndexError,UnicodeError):continue
        if z==e and t and t.casefold().endswith('.sldprt'):out.append((p-len(EXT),p,a,t))
    return out
for line in proc.stdout:
    h,c,rr,H=json.loads(line)
    d={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=d['CMgr'];j,hb=d['Header2']
    for cc,jj,a,x,y,bound in W.pop(h):
        assert(c,j)==(cc,jj)and high(hb,a)and extent(hb,x,y)==y and hb[y:bound]==b'\x02\x00\x00'
        e,t=string(hb,x);assert e==y and t
        src=hb[x:y];C['sourceStrings']+=1
        hits=[];pairs=[];u=b.find(src)
        while u>=0:
            v=u+len(src);assert extent(b,u,v)==v
            hits.append([u,v])
            e=u-2 if high(b,u-2)else u-len(HANDLE) if b[u-len(HANDLE):u]==HANDLE else -1
            if e>=0:
                path=[(s,p,q)for s,p,q,doc in endsAt(b,e)if basename(doc)==basename(t)]
                if len(path)==1:
                    s,p,q=path[0];pairs.append([s,p,q,e,u,v]);C['literalFirstHandle']+=q-p==len(HANDLE);C['literalSecondHandle']+=u-e==len(HANDLE)
                elif len(path)>1:C['ambiguousPathStarts']+=1
            u=b.find(src,u+1)
        C['exactStringHits']+=len(hits);C['filesWithExactString']+=bool(hits);C['pathPairs']+=len(pairs);C['uniquePairFiles']+=len(pairs)==1;C['multiplePairFiles']+=len(pairs)>1
        if len(pairs)==1:
            s,lead,q,p,u,v=pairs[0]
            for dx in(-4,-2,2,4):
                C['pairShiftTests']+=1
                shift[dx]+=extent(b,q+dx,p)==p and b[q+dx:p]==b[q:p]and b[u+dx:v+dx]==src
        rows.append([h,i,c,len(b),sha256(b).hexdigest(),j,x,y,hits,pairs])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,shifted=shift,rows=sorted(rows),refused=refused),sort_keys=True,separators=(',',':')))
