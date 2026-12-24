"""Check CusProps literal-list lead words and bounded terminal zeros."""
import argparse
import base64
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','lists'):
    P.add_argument(k)
p=P.parse_args()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')
}[p.mode]
if (p.names,p.lists)==('-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in (p.names,p.lists)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,listProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']}
groups=defaultdict(list)
for r in listProof['groupRows']:groups[r[0]].append(r)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"

proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
classes=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c')
C=Counter();widths=Counter();shift=Counter();tails=Counter();mapped=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,rr,H=json.loads(line)
    i,n,v=next(r for r in rr if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,prior,nameRows=W.pop(h)
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    C['matchingStreams']+=1
    tag=literal('moCutListPropContainer_c')
    ca=b.find(tag)
    if ca>=0 and [ca,ca+len(tag),'cusProps.literalClassDeclaration']in prior:
        cz=ca+len(tag)
        C['cutListClass']+=1
        if b.find(tag,ca+1)<0 and len(b)-cz in (10,14,15) and not any(b[cz:]):
            C['cutListZeroTail']+=1
            tails[len(b)-cz]+=1
            for d in(-4,-2,2,4):
                shift['classTail'+str(d)]+=b.startswith(tag,ca+d)and len(b)-cz-d in(10,14,15)and not any(b[cz+d:])
            if any(a==cz and z==len(b)for a,z,k in prior):
                C['alreadyMappedTail']+=1
            else:
                assert not any(cz<z and a<len(b)for a,z,k in prior)
                C['newTail']+=1
                fields=[[cz,len(b),'cusProps.literalCutListZeroTailUnknown']]
                rows.append([h,i,c,length,hsh,'terminal',[[ca,cz]],fields])
                mapped[fields[0][2]]+=len(b)-cz
        else:
            refused.append([h,i,c,'cutListTail'])
    if h not in groups:continue
    C['checkedListStreams']+=1
    seq=[]
    for k in classes:
        t=literal(k);a=b.find(t)
        if a<0 or [a,a+len(t),'cusProps.literalClassDeclaration']not in prior:break
        seq.append((a,a+len(t)))
    if len(seq)!=len(classes):
        refused.append([h,i,c,'literalSequence'])
        continue
    (r0,r1),(c0,c1),(f0,f1),(s0,s1),(l0,l1),(p0,p1)=seq
    good=[x for x in groups[h]if x[3]=='literal']
    if len(good)!=1 or good[0][4]is not None or good[0][5]!=l1:
        refused.append([h,i,c,'literalListScope'])
        continue
    count=good[0][7]
    if not(r0==0 and r1+16==c0 and c1==f0 and s0-f1 in(0,2)and b[f1:s0]==bytes(s0-f1)and l0-s1==2 and b[s1:l0]==b'\x01\x00'and l1+2==p0 and struct.unpack_from('<H',b,l1)[0]==count):
        refused.append([h,i,c,'rootBoundaries'])
        continue
    C['boundedPrefix']+=1
    widths[s0-f1]+=1
    fields=[[s1,l0,'cusProps.literalListLeadWordOneUnknown']]
    if s0>f1:fields.append([f1,s0,'cusProps.literalListLeadZeroWordUnknown'])
    for d in(-4,-2,2,4):
        shift['bridge'+str(d)]+=b[s1+d:l0+d]==b'\x01\x00'and b.startswith(literal(classes[4]),l0+d)
    for a,z,k in fields:
        assert not any(a<v and u<z for u,v,k0 in prior)
        mapped[k]+=z-a
    rows.append([h,i,c,length,hsh,'root',list(map(list,seq)),sorted(fields)])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,leadWidths=widths,tailWidths=tails,shifted=shift,mapped=mapped,refused=sorted(refused),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
