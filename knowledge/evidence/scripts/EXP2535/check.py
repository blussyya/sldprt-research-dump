"""Check saved property-list count and name-slot ordinals against EXP-2534."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','proof'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
sha={'original':'5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','net':'8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da'}[p.mode]
raw=base64.b64decode(sys.stdin.buffer.read()) if p.proof=='-' else Path(p.proof).read_bytes()
assert sha256(raw).hexdigest()==sha
prior=json.loads(lzma.decompress(raw))
W={r[0]:r for r in prior['rows']}
assert len(W)==(163 if p.mode=='original' else 350)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
names=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','moCutListPropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c','moCusPropStringElem_c','moCusPropMassPropEle_c','moCusPropPRP_c')
def declaration(name):
    return b'\xff\xff\x01\x00'+struct.pack('<H',len(name))+name.encode('ascii')
D={k:declaration(k)for k in names}
def word(b,q):return struct.unpack_from('<I',b,q)[0]
C=Counter();by=Counter();rows=[];refused=[];shifted=Counter()
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,streamSha,spans,priorNames=W.pop(h)
    assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,streamSha)
    C['matchingStreams']+=1
    found=[]
    for k,t in D.items():
        a=b.find(t)
        while a>=0:
            found.append([a,a+len(t),k]);a=b.find(t,a+1)
    found.sort()
    assert found and found[0]==[0,len(D['moCusPropMgr_c']),'moCusPropMgr_c']
    lists=[r for r in found if r[2]=='moAdvCusPropList_c']
    if not lists:continue
    C['listArchives']+=1;assert len(lists)==1
    listAt,begin,_=lists[0]
    bound=next((a for a,z,k in found if a>=begin and k=='moCutListPropContainer_c'),len(b))
    n=struct.unpack_from('<H',b,begin)[0]
    starts=[a for a,z in priorNames if 8<=a and z<=bound and a>=begin]
    vals=[word(b,a-8)for a in starts]
    C['withNames']+=bool(vals)
    if vals!=list(range(n)):
        refused.append([h,i,c,listAt,begin,bound,n,len(vals),'ordinalSequence'])
        continue
    C['completeZeroBased']+=1
    if n<2:
        refused.append([h,i,c,listAt,begin,bound,n,len(vals),'trivialSequence'])
        continue
    C['completeNontrivial']+=1
    prev=next((r for r in reversed(found)if r[1]<=listAt),None)
    adv=next((r for r in found if r[0]>=begin),None)
    guard=prev is not None and prev[2]=='suObList' and prev[1]+2==listAt and b[prev[1]:prev[1]+2]==b'\x01\x00' and adv is not None and adv[0]==begin+2 and adv[2]=='moAdvCusProp_c'
    if not guard:
        refused.append([h,i,c,listAt,begin,bound,n,len(vals),'classGuard'])
        continue
    C['classGuard']+=1
    candidates=[]
    for a in range(begin,bound-3):
        if b[a:a+3]!=b'\xff\xfe\xff' or a<8 or word(b,a-4)not in(9,11,41,43,73):continue
        w=b[a+3]
        if not 1<=w<=254:continue
        z=a+4+2*w
        if z+4<=bound and b[z:z+4]==bytes(4):candidates.append(a)
    if candidates!=starts:
        refused.append([h,i,c,listAt,begin,bound,n,len(candidates),'extraOrMissingShape'])
        continue
    C['accepted']+=1;C['ordinalFields']+=n;by[c]+=1
    for d in(-4,-2,2,4):
        shifted['ordinal'+str(d)]+=all(word(b,a-8+d)==v for a,v in zip(starts,vals))
        shifted['count'+str(d)]+=struct.unpack_from('<H',b,begin+d)[0]==n
    fields=[[begin,begin+2,'cusProps.checkedAdvancedPropertyCountLE16']]
    fields.extend([a-8,a-4,'cusProps.checkedPropertyOrdinalLE32']for a in starts)
    fields.sort()
    assert all(0<=a<z<=len(b)for a,z,k in fields)
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    assert all(not(a<v and u<z)for a,z,k in fields for u,v,old in spans)
    rows.append([h,i,c,length,streamSha,listAt,begin,bound,n,starts,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=sha,counts=C,bySaveCode=by,rows=sorted(rows),refused=sorted(refused),shifted=shifted),sort_keys=True,separators=(',',':')))
