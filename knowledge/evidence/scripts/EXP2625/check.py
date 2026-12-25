"""Bound two opaque counted string frames before checked metadata class literals."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
paths=(2534,2598)
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in paths]
assert tuple(sha256(b).hexdigest()for b in P)=={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','fa3128cc5879b5544e697136e6944de59b85dbd072fa72c18d2b39af200ba09d'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','baf560949f482325782866c9acc486ab256a0f1b2199c7263c973c87bad6c4a3')
}[mode]
A,B=[json.loads(lzma.decompress(b))for b in P]
K={(r[0],r[1]):r[2:6]for r in A['rows']};W={(r[0],r[1]):r[2:]for r in B['rows']}
def literal(s):return b'\xff\xff\x01\x00'+struct.pack('<H',len(s))+s.encode('ascii')
widths={'moCutListPropContainer_c':(12,14),'moCusPropPRP_c':(16,),'moCusPropStringElem_c':(16,)}
T={literal(s):s for s in widths};EX=literal('moCusPropMassPropEle_c')
def counted(b,p,end):
    if p<0 or p+4>end or b[p:p+3]!=bytes.fromhex('fffeff')or b[p+3]==255:return None
    z=p+4+2*b[p+3]
    return z if z<=end else None
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h,i in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();shift=collections.Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,rr,_=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
    cc,n,hs,names=W.pop((h,i));assert (c,len(b),sha256(b).hexdigest())==(cc,n,hs)
    cc,n0,hs0,spans=K[h,i];assert(c,n,hs)==(cc,n0,hs0)
    classes=[(a,z)for a,z,k in spans if k=='cusProps.literalClassDeclaration']
    C['checkedStreams']+=1
    for j,(nameAt,nameEnd,kind)in enumerate(names):
        start=nameEnd+4
        bound=names[j+1][0]-8 if j+1<len(names)else len(b)
        if start>bound:continue
        assert b[nameEnd:start]==bytes(4)
        candidates=[(a,z)for a,z in classes if start<=a<z<=bound]
        if not candidates:continue
        a,z=min(candidates);C['firstLiteralAfterName']+=1
        if b[a:z]==EX:
            C['excludedPhysicalClassFence']+=1;continue
        k=T.get(b[a:z])
        if not k:
            C['otherLiteralFence']+=1;continue
        C['eligibleLiteralFence']+=1
        p=counted(b,start,a);q=counted(b,p,a)if p is not None else None
        if p is None or q is None or a-q not in widths[k]:
            refused.append([h,i,c,start,a,k,'frameOrSuffixWidth']);continue
        # Count both short headers with exact ends, not their string contents.
        for x,y in ((start,p),(p,q)):
            for dx in(-4,-2,2,4):
                C['shiftTests']+=1;shift[dx]+=counted(b,x+dx,a)==y
        C['checkedStringPairs']+=1;C['stringBytes']+=q-start;by[k,a-q]+=1
        rows.append([h,i,c,n,hs,start,a,k,[[start,p],[p,q]],a-q])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,byClassAndSuffix={k+':'+str(n):v for(k,n),v in sorted(by.items())},shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
