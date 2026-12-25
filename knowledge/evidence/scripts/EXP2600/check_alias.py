"""Check local string-element class tags in previously bounded alternate property intervals."""
from collections import Counter,defaultdict
from hashlib import sha256
import argparse,base64,json,lzma,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','alternate','direct','delayed'):P.add_argument(k)
p=P.parse_args()
paths=(p.alternate,p.direct,p.delayed)
raw=[base64.b64decode(x)for x in json.load(sys.stdin)]if all(x=='-'for x in paths)else[Path(x).read_bytes()for x in paths]
pins={'original':('57ee20d46b0dcd0f4dedaddacf57a71bb744b6776cf6602dcc2f16c992b9ca04','2fcc87927629acef7156d78ea9541704737aacb9d4710fd27a566062634ec51d','66b770a88740c91d3249ef3abf9297ed3a7b9de745b32e81e485c30e5ac8b774'),'net':('8b441ef996596018b24571cb02dc43606e43d0ffc1dbba8dfde9c2a5fd06a767','24a1c4e548e42d3682971bbaa7edf44949605640d97ff2baa0afb89791f7abb9','aaf90fc3c05ea3797b0bc23188ca3669406c9d41f8ad018d6aad9eb0b3e4aed5')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
alt,direct,delayed=[json.loads(lzma.decompress(x))for x in raw]
W=defaultdict(list)
for r in alt['rows']:W[r[0]].append(r)
directClasses={}
for h,i,c,n,hs,lo,hi,q,kind,sequence,immediate,fields in direct['rows']:
    if immediate:
        k=(h,i);v=(sequence[-1][1]+2,13,n,hs)
        assert directClasses.setdefault(k,v)==v
refused={(r[0],r[1],r[3])for r in delayed['refused']}
delayedClasses={}
for h,i,c,apEnd,classAt,slot,trace,count in delayed['allocations']:
    if(h,i,classAt)in refused:continue
    assert(h,i)not in delayedClasses
    delayedClasses[h,i]=(classAt,slot,trace,count)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
T=literal('moCusPropStringElem_c')
M=literal('moCusPropMassPropEle_c')
cs=bytes.fromhex('fffeff')
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=cs or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    return(a,z)if z<=hi else None
C=Counter();shift=Counter();rows=[];tailRows=[];byCode=Counter();unresolved=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    C['files']+=1
    for hh,ii,cc,length,hsh,kind,lo,hi,src,spans in W.pop(h):
        assert(h,c,len(b),sha256(b).hexdigest(),i)==(hh,cc,length,hsh,ii)
        fs=[(a,z)for a,z,k in spans if k=='cusProps.boundedOpaqueUnicodeCString']
        assert len(fs)==2
        q=fs[1][1];C['intervals']+=1
        a=q+16
        assert b[q+12:q+16]==bytes.fromhex('0b800100')and b.find(M,lo,hi)<0
        f=frame(b,a+2,lo,hi);g=frame(b,f[1],lo,hi)if f else None
        assert f and g and hi-g[1]==12
        if src is not None:
            C['sameListTerminalWitness']+=1
            assert b[src:src+12]==b[q:q+12]==bytes.fromhex('ffffffff0100000000000000')
            if b[g[1]:hi]==b[src:src+12]:
                C['sameListTerminalCopy']+=1
                for d in(-4,-2,2,4):
                    shift['suffix'+str(d)]+=b[g[1]+d:hi+d]==b[src:src+12]
                    shift['source'+str(d)]+=b[src+d:src+d+12]==b[g[1]:hi]
                tailRows.append([h,i,c,length,hsh,lo,hi,src,g[1],hi])
        known=directClasses.get((h,i))
        delayed=delayedClasses.get((h,i))
        assert not(known and delayed)
        if known:
            at,slot,n0,hs0=known
            assert(n0,hs0)==(length,hsh)
            reason='immediate'
        elif delayed:
            at,slot,_,_=delayed
            reason='delayed'
        else:
            unresolved.append([h,i,c,lo,hi,'noAllocatedStringClass']);continue
        assert b[at:at+len(T)]==T
        if at>=a:
            unresolved.append([h,i,c,lo,hi,'declarationNotEarlier']);continue
        C['earlierStringClass']+=1
        if struct.unpack_from('<H',b,a)[0]!=0x8000+slot:
            unresolved.append([h,i,c,lo,hi,'differentChildAlias']);continue
        C['exactLocalStringAlias']+=1;C[reason]+=1;byCode[c]+=1
        f=frame(b,a+2,lo,hi);g=frame(b,f[1],lo,hi)if f else None
        assert f and g and hi-g[1]==12
        for d in(-4,-2,2,4):
            shift[str(d)]+=struct.unpack_from('<H',b,a+d)[0]==0x8000+slot
        rows.append([h,i,c,length,hsh,lo,hi,at,slot,reason,a,[f,g]])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,shifted=shift,rows=sorted(rows),tailRows=sorted(tailRows),byCode=byCode,refused=sorted(unresolved)),sort_keys=True,separators=(',',':')))
