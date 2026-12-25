"""Check opaque paired strings at refused document-path matches."""
import sys,json,lzma,base64,subprocess,collections,struct
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP210'));from header_logs import read as header
sys.path.insert(0,str(S/'EXP191'));from manager import string
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2530/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa','net':'eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19'}[mode]
W={}
for h,i,c,a,z,n,stamp,fields,k in json.loads(lzma.decompress(P))['rows']:
    left=[(u,v)for u,v,k0,*_ in fields if k0=='headerLog.externalShapeFinalCStringUnknownRole']
    right=[(u,v)for u,v,k0,*_ in fields if k0=='headerLog.prePairCountedUnicodeCStringUnknownRole']
    if not left or not right:continue
    assert len(left)==len(right)==1 and a<left[0][0]<left[0][1]<=right[0][0]<right[0][1]<=z
    W[h]=(i,c,a,z,n,left[0],right[0])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
node=node.replace('CMgr|CMgrHdr2','Header2').replace('CMgr$/i','Header2$/i')
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();opaque=[];forms=collections.Counter();opaqueShift=collections.Counter()
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def basename(t):return t.replace('\\','/').rsplit('/',1)[-1].casefold().removesuffix('.sldprt')
def extent(b,a,z):
    if not(0<=a<a+4<=z<=len(b))or b[a:a+3]!=bytes.fromhex('fffeff')or b[a+3]==255:return None
    e=a+4+2*b[a+3]
    return e if e<=z else None
typed={0x8003:b'su_CStringArray',0x8008:b'moLogs_c',0x800a:b'moStamp_c'}
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Header2'));b=base64.b64decode(v)
    ii,cc,a,z,n,left,right=W.pop(h);assert(i,c,len(b))==(ii,cc,n)
    start,stop=left;bound,end=right
    assert extent(b,start,stop)==stop and extent(b,bound,end)==end and string(b,start)[0]==stop and string(b,bound)[0]==end
    q,log,logs,spans=header(b,c);assert q==a
    classes={};slot=1
    for u,v,k in spans:
        if k=='classDeclaration':
            assert b[u:u+2]==bytes.fromhex('ffff')and u+6+u16(b,u+4)==v
            t=b[u+6:v];assert t not in classes.values();classes[slot]=t;slot+=2;C['literalClasses']+=1
        elif k=='classReference':
            tag=u16(b,u);assert tag in typed and classes[tag&0x7fff]==typed[tag];slot+=1;C['typedReferences']+=1
    ext=next(k for k,v in classes.items()if v==b'moExtObject_c')
    handle=next(k for k,v in classes.items()if v==b'moCStringHandle_c')
    assert slot==handle+2
    tag=struct.pack('<HH',0x8000|ext,0x8000|handle);handleTag=tag[2:]
    C['windows']+=1;C['windowBytes']+=bound-stop;pairs=[]
    for s in range(stop,bound-3):
        if b[s:s+4]!=tag:continue
        C['classPairCandidates']+=1
        x=s+4;y=extent(b,x,bound)
        if y is None or y+2>bound or b[y:y+2]!=handleTag:
            refused.append([h,i,c,s,'pathExtentOrSecondLead']);continue
        lo=y+2;hi=extent(b,lo,end)
        if hi is None or(lo<bound<hi)or(lo==bound and hi!=end):
            refused.append([h,i,c,s,'nameExtent']);continue
        ey,p=string(b,x);ez,t=string(b,lo)
        assert(ey,ez)==(y,hi)
        if not(p and t and p.casefold().endswith('.sldprt')and basename(p)==basename(t)):
            refused.append([h,i,c,s,'basename'])
            tr=b[hi:hi+3]
            if tr not in (bytes.fromhex('020000'),bytes.fromhex('030000'),bytes.fromhex('050000'),bytes.fromhex('030001'))or hi+3>end+3:
                C['opaqueTrailerRefused']+=1;continue
            if hi!=end and hi+3>bound:C['opaqueBoundsRefused']+=1;continue
            shape=(bool(p),bool(t),tr.hex());forms[shape]+=1;C['opaquePairs']+=1
            for dx in(-4,-2,2,4):
                C['opaqueShiftTests']+=1;opaqueShift[dx]+=b[s+dx:s+4+dx]==tag and b[x+dx:y+dx]==b[x:y]and b[lo+dx:hi+dx]==b[lo:hi]and b[hi+dx:hi+3+dx]==tr
            opaque.append([h,i,c,len(b),sha256(b).hexdigest(),s,x,y,lo,hi,hi+3,list(shape)])
            continue
        C['pairs']+=1;C['withPrePairName']+=lo==bound
        for dx in(-4,-2,2,4):
            C['shiftTests']+=1;shift[dx]+=b[s+dx:s+4+dx]==tag and b[x+dx:y+dx]==b[x:y]and b[lo+dx:hi+dx]==b[lo:hi]
        pairs.append([s,x,y,lo,hi])
    assert all(p[4]<=q[0]for p,q in zip(pairs,pairs[1:]))
    C['filesWithPairs']+=bool(pairs)
    rows.append([h,i,c,len(b),sha256(b).hexdigest(),stop,bound,end,ext,handle,pairs])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,shifted=shift,rows=sorted(rows),refused=sorted(refused),opaque=sorted(opaque),forms=[[p,t,tr,n]for(p,t,tr),n in sorted(forms.items())],opaqueShifted=opaqueShift),sort_keys=True,separators=(',',':')))
