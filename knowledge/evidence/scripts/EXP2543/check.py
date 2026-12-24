"""Check repeated CusProps bridge prefixes and bounded post-name zero words."""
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
for k in ('scripts','reader','fixtures','mode','names','strings','terminal','lists','expanded','zero'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777','59570ff4dde7a14bdb63d61b26c7c3639a414703583711d714b6ddf39f1c464a','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c','66b770a88740c91d3249ef3abf9297ed3a7b9de745b32e81e485c30e5ac8b774'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0','e41f4e6079115734be08f8f47bd80613f591a9474918afe9e4a9a0c2e1fc3487','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332','aaf90fc3c05ea3797b0bc23188ca3669406c9d41f8ad018d6aad9eb0b3e4aed5')
}[p.mode]
paths=(p.names,p.strings,p.terminal,p.lists,p.expanded,p.zero)
if paths==('-','-','-','-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in paths]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,stringProof,terminalProof,listProof,expandedProof,zeroProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']};groups=defaultdict(list);additional=defaultdict(dict);bridges=defaultdict(list);terminals=defaultdict(list)
for r in listProof['groupRows']:groups[r[0]].append(r)
for h,i,c,a,z,ids in listProof['nameRows']:additional[h][a]=z
for h,i,c,n,hsh,lo,hi,k,fs in stringProof['rows']:bridges[h].append((lo,hi,k,fs))
for h,i,c,n,hsh,lo,hi,k,src,fs in terminalProof['rows']:terminals[h].append((lo,hi,k,fs))
for h,i,c,n,hsh,kind,lo,hi,k,fields in expandedProof['rows']:
    if k in('literalBridge','shortBridge'):
        fs=[r for r in fields if r[2]=='cusProps.boundedOpaqueUnicodeCString']
        bridges[h].append((lo,hi,k,fs))
    else:terminals[h].append((lo,hi,k,fields))
for h,i,c,n,hsh,kind,lo,hi,k,fields in zeroProof['rows']:
    if k=='zeroChildBridge':
        fs=[r for r in fields if r[2]=='cusProps.boundedOpaqueUnicodeCString']
        bridges[h].append((lo,hi,k,fs))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in groups])),'original'],stdout=subprocess.PIPE)
C=Counter();kinds=Counter();mapped=Counter();shifted=Counter();rows=[]
pattern=struct.pack('<III',0xffffffff,1,0)
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,prior,nameRows=W[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    ends=dict(nameRows)|additional[h]
    C['matchingStreams']+=1
    for _,_,_,kind,head,at,bound,count,starts,vals,fields0 in groups[h]:
        bounds={(ends[a],nextA-8)for a,nextA in zip(starts,starts[1:])}
        possible=[(fs[-1][0],lo,hi,k)for lo,hi,k,fs in terminals[h]if lo==ends[starts[-1]]and hi==bound]
        assert len(possible)<=1
        for lo,hi,k,fs in bridges[h]:
            if(lo,hi)not in bounds:continue
            C['checkedBridges']+=1
            assert fs[0][0]==lo+4 and b[lo:lo+4]==bytes(4)
            spans=[[lo,lo+4,'cusProps.boundedNamePostZeroWordUnknown']]
            q=fs[1][1]
            C['prefixPattern']+=b[q:q+12]==pattern
            source=None
            if possible:
                C['sameGroupTerminal']+=1
                t,tl,th,tk=possible[0]
                assert b[t:t+12]==pattern
                if b[q:q+12]==b[t:t+12]:
                    C['exactGroupPrefixCopy']+=1;kinds[kind+'/'+k]+=1
                    source=t
                    spans.append([q,q+12,'cusProps.exactTerminalPrefixCopyUnknown'])
                    for d in(-4,-2,2,4):
                        shifted['source'+str(d)]+=b[t+d:t+d+12]==b[q:q+12]
                        shifted['target'+str(d)]+=b[q+d:q+d+12]==b[t:t+12]
            for a,z,k0 in spans:mapped[k0]+=z-a
            rows.append([h,i,c,length,hsh,kind,lo,hi,k,source,spans])
        if possible:
            t,lo,hi,k=possible[0]
            fs=next(fs for a,z,k0,fs in terminals[h]if(a,z)==(lo,hi))
            assert fs[0][0]==lo+4 and b[lo:lo+4]==bytes(4)
            C['checkedTerminal']+=1
            spans=[[lo,lo+4,'cusProps.boundedNamePostZeroWordUnknown']]
            mapped[spans[0][2]]+=4
            rows.append([h,i,c,length,hsh,kind,lo,hi,'terminal/'+k,None,spans])
assert proc.wait()==0
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,kinds=kinds,mapped=mapped,shifted=shifted,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
