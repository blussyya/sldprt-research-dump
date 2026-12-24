"""Check the zero/one child lead of directly framed advanced-property objects."""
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
for k in ('scripts','reader','fixtures','mode','names','strings','lists','expanded'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332')
}[p.mode]
if (p.names,p.strings,p.lists,p.expanded)==('-','-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in(p.names,p.strings,p.lists,p.expanded)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,stringProof,listProof,expandedProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']}
groups=defaultdict(list);bridges=defaultdict(list)
for r in listProof['groupRows']:groups[r[0]].append(r)
for h,i,c,n,hsh,lo,hi,k,fields in stringProof['rows']:bridges[h].append((lo,hi,k,fields))
for h,i,c,n,hsh,kind,lo,hi,k,fields in expandedProof['rows']:
    if k in('shortBridge','literalBridge'):
        fs=[r for r in fields if r[2]=='cusProps.boundedOpaqueUnicodeCString']
        assert len(fs)==3
        bridges[h].append((lo,hi,k,fs))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in groups])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
AP=literal('moAdvCusProp_c');T=literal('moCusPropStringElem_c')
pref=bytes.fromhex('fffeff')
C=Counter();types=Counter();mapped=Counter();shift=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,oldSpans,nameRows=W[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    C['matchingStreams']+=1
    a0=b.find(AP);apEnd=a0+len(AP)
    immediate=b[apEnd:apEnd+2]==b'\x01\x00'and b[apEnd+2:apEnd+2+len(T)]==T
    for _,_,_,kind,head,countAt,bound,count,starts,vals,fields0 in groups[h]:
        if not starts:continue
        C['firstSlots']+=1
        if kind=='literal':
            assert countAt+2==a0
            begin=apEnd
        else:
            assert b[head+8:head+10]==bytes.fromhex('0b80')
            begin=head+10
        fence=starts[0]-8
        w=u16(b,begin)
        spans=[[begin,begin+2,'cusProps.advancedPropertyChildPresenceLE16']]
        if w==0 and fence==begin+2:
            C['firstZeroChild']+=1;typ='zero'
        elif w==1:
            a=begin+2
            if b[a:a+len(T)]==T:
                q=a+len(T);typ='literalChild'
            elif immediate and u16(b,a)==0x800d:
                q=a+2;typ='directShortChild'
                spans.append([a,q,'cusProps.stringElementLocalClassTagLE16'])
            else:
                refused.append([h,i,c,begin,fence,kind,'unconfirmedChild'])
                continue
            if not(q+4<=fence and b[q:q+3]==pref and b[q+3]!=255 and q+4+2*b[q+3]==fence):
                refused.append([h,i,c,begin,fence,kind,'childFrame'])
                continue
            C['firstOneChild']+=1
            spans.append([q,fence,'cusProps.boundedLeadingOpaqueUnicodeCString'])
        else:
            refused.append([h,i,c,begin,fence,kind,'lead'])
            continue
        types[kind+'/'+typ]+=1
        for d in(-4,-2,2,4):
            shift['first'+str(d)]+=u16(b,begin+d)==w
        for a,z,k in spans:mapped[k]+=z-a
        rows.append([h,i,c,length,hsh,'first',begin,fence,kind,typ,spans])
    for lo,hi,kind,fs in bridges[h]:
        C['bridgeSlots']+=1
        q=fs[1][1];a=q+14
        assert b[q+12:q+16]==bytes.fromhex('0b800100')
        if kind=='literalBridge':
            assert b[q+16:fs[2][0]]==T
            typ='literalChild'
        elif immediate and u16(b,q+16)==0x800d and fs[2][0]==q+18:
            typ='directShortChild'
        else:
            C['unassignedBridgeChild']+=1
            continue
        C['bridgeOneChild']+=1;types['bridge/'+typ]+=1
        for d in(-4,-2,2,4):
            shift['bridge'+str(d)]+=u16(b,a+d)==1
        span=[a,a+2,'cusProps.advancedPropertyChildPresenceLE16']
        mapped[span[2]]+=2
        rows.append([h,i,c,length,hsh,'bridge',lo,hi,kind,typ,[span]])
assert proc.wait()==0
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,types=types,mapped=mapped,shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
