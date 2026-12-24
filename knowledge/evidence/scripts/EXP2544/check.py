"""Frame the leading strings of a distinct checked CusProps interval shape."""
import argparse
import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','terminal','lists','expanded'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','59570ff4dde7a14bdb63d61b26c7c3639a414703583711d714b6ddf39f1c464a','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','e41f4e6079115734be08f8f47bd80613f591a9474918afe9e4a9a0c2e1fc3487','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332')
}[p.mode]
paths=(p.names,p.terminal,p.lists,p.expanded)
if paths==('-','-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in paths]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,terminalProof,listProof,expandedProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']};groups=defaultdict(list);extra=defaultdict(dict);terminal=defaultdict(list)
for r in listProof['groupRows']:groups[r[0]].append(r)
for h,i,c,a,z,ids in listProof['nameRows']:extra[h][a]=z
for h,i,c,n,hsh,lo,hi,k,src,fs in terminalProof['rows']:terminal[h].append((lo,hi,fs[-1][0]))
for h,i,c,n,hsh,kind,lo,hi,k,fields in expandedProof['rows']:
    if k in('eof','literalCutList','shortList'):terminal[h].append((lo,hi,fields[-1][0]))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in groups])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
M=literal('moCusPropMassPropEle_c')
cs=bytes.fromhex('fffeff');pref=struct.pack('<III',0xffffffff,1,0)
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=cs or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    return(a,z)if z<=hi else None
C=Counter();kinds=Counter();mapped=Counter();shift=Counter();rows=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,prior,nameRows=W[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    C['matchingStreams']+=1
    ends=dict(nameRows)|extra[h]
    for _,_,_,kind,head,at,bound,count,starts,vals,fields0 in groups[h]:
        C['groups']+=1
        sources=[t for lo,hi,t in terminal[h]if lo==ends[starts[-1]]and hi==bound]
        assert len(sources)<=1
        for a,nextA in zip(starts,starts[1:]):
            lo=ends[a];hi=nextA-8;C['intervals']+=1
            if b.find(M,lo,hi)>=0:
                C['excludedLiteralClass']+=1
                continue
            fs=[r for p0 in range(lo,hi-3)if(r:=frame(b,p0,lo,hi))]
            if len(fs)!=4:continue
            (a0,z0),(a1,z1),(a2,z2),(a3,z3)=fs
            if not(a0==lo+4 and a1==z0 and a2-z1==18 and a3==z2 and hi-z3==12 and b[lo:lo+4]==bytes(4)):continue
            if b[z1+12:z1+16]!=bytes.fromhex('0b800100'):continue
            C['fourFrameShape']+=1;kinds[kind]+=1
            # The first two counted frames are outside the alternative child payload.
            # Do not assign the child frames or their values.
            spans=[[lo,lo+4,'cusProps.boundedNamePostZeroWordUnknown'],
                   [a0,z0,'cusProps.boundedOpaqueUnicodeCString'],
                   [a1,z1,'cusProps.boundedOpaqueUnicodeCString'],
                   [z1+12,z1+14,'cusProps.advancedPropertyLocalClassTagLE16']]
            C['bridgePrefixPattern']+=b[z1:z1+12]==pref
            src=None
            if sources and b[sources[0]:sources[0]+12]==b[z1:z1+12]==pref:
                src=sources[0]
                spans.append([z1,z1+12,'cusProps.exactTerminalPrefixCopyUnknown'])
                C['sameGroupPrefix']+=1
                for d in(-4,-2,2,4):
                    shift['source'+str(d)]+=b[src+d:src+d+12]==b[z1:z1+12]
                    shift['target'+str(d)]+=b[z1+d:z1+d+12]==b[src:src+12]
            for a,z in fs[:2]:
                for d in(-4,-2,2,4):
                    r=frame(b,a+d,lo,hi)
                    shift['leadingString'+str(d)]+=r is not None and r[1]==z
            for d in(-4,-2,2,4):
                shift['advancedTag'+str(d)]+=struct.unpack_from('<H',b,z1+12+d)[0]==0x800b
            spans.sort()
            for a,z,k in spans:mapped[k]+=z-a
            rows.append([h,i,c,length,hsh,kind,lo,hi,src,spans])
assert proc.wait()==0
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,kinds=kinds,mapped=mapped,shifted=shift,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
