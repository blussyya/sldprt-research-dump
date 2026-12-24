"""Replay zero-child property objects to assign delayed string-element aliases."""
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
for k in ('scripts','reader','fixtures','mode','names','lists','strings','expanded','presence'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777','8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c','8c2ae10c8f6843385edc2c6101917ba7cebe9f06d6c6c825ce2ad376928f1439'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0','72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332','a19fee90e3f872e9c8c2ce8aca162f3b1cf08d41fdcf09a9afffb544a0a0f798')
}[p.mode]
paths=(p.names,p.lists,p.strings,p.expanded,p.presence)
if paths==('-','-','-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in paths]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,listProof,stringProof,expandedProof,presenceProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']};groups=defaultdict(list);extra=defaultdict(dict);bridges=defaultdict(list)
for r in listProof['groupRows']:groups[r[0]].append(r)
for h,i,c,a,z,ids in listProof['nameRows']:extra[h][a]=z
for h,i,c,n,hsh,lo,hi,k,fs in stringProof['rows']:bridges[h].append((lo,hi,k,fs))
for h,i,c,n,hsh,kind,lo,hi,k,fields in expandedProof['rows']:
    if k in('shortBridge','literalBridge'):
        fs=[r for r in fields if r[2]=='cusProps.boundedOpaqueUnicodeCString']
        assert len(fs)==3
        bridges[h].append((lo,hi,k,fs))
firstZero={(h,i,lo,hi)for h,i,c,n,hs,where,lo,hi,kind,typ,fields in presenceProof['rows']if where=='first'and kind=='literal'and typ=='zero'}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in groups])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
AP=literal('moAdvCusProp_c');T=literal('moCusPropStringElem_c')
prefix=struct.pack('<III',0xffffffff,1,0);cs=bytes.fromhex('fffeff')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=cs or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    return(a,z)if z<=hi else None
C=Counter();slots=Counter();mapped=Counter();shift=Counter();rows=[];allocations=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(r for r in raw if r[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,old,nameRows=W[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    ends=dict(nameRows)|extra[h]
    C['matchingStreams']+=1
    for _,_,_,kind,head,countAt,bound,count,starts,vals,fields in groups[h]:
        C['groups']+=1
        zeroFrames={}
        for x,nextA in zip(starts,starts[1:]):
            lo=ends[x];hi=nextA-8
            fs=[r for a in range(lo,hi-3)if(r:=frame(b,a,lo,hi))]
            if len(fs)!=2:continue
            (a0,z0),(a1,z1)=fs
            if not(a0==lo+4 and a1==z0 and hi-z1==16 and b[lo:lo+4]==bytes(4)and b[z1:hi]==prefix+bytes.fromhex('0b800000')):continue
            C['zeroChildBridges']+=1
            zeroFrames[lo,hi]=z1
            spans=[[a,z,'cusProps.boundedOpaqueUnicodeCString']for a,z in fs]
            spans.extend([[z1+12,z1+14,'cusProps.advancedPropertyLocalClassTagLE16'],[z1+14,z1+16,'cusProps.advancedPropertyChildPresenceLE16']])
            for a,z in fs:
                for d in(-4,-2,2,4):
                    r=frame(b,a+d,lo,hi)
                    shift['string'+str(d)]+=r is not None and r[1]==z
            for d in(-4,-2,2,4):
                shift['advanced'+str(d)]+=u16(b,z1+12+d)==0x800b
                shift['zeroWord'+str(d)]+=u16(b,z1+14+d)==0
            for a,z,k in spans:mapped[k]+=z-a
            rows.append([h,i,c,length,hsh,kind,lo,hi,'zeroChildBridge',spans])
        if kind!='literal'or not starts:continue
        apEnd=b.find(AP)+len(AP);first=starts[0]-8
        if(h,i,apEnd,first)not in firstZero:
            continue
        assert b[apEnd:apEnd+2]==bytes(2)and first==apEnd+2
        countMap=13
        trace=[]
        for a,nextA in zip(starts,starts[1:]):
            lo=ends[a];hi=nextA-8
            if (lo,hi)in zeroFrames:
                countMap+=1
                trace.append([lo,hi,zeroFrames[lo,hi]])
                continue
            # The first literal string-element declaration may follow this next object.
            pair=[(l,r,k,fs)for l,r,k,fs in bridges[h]if(l,r)==(lo,hi)]
            if len(pair)!=1 or pair[0][2]!='literalBridge':
                break
            _,_,k,fs=pair[0]
            q=fs[1][1];classAt=q+16
            if b[q:q+12]!=prefix or b[q+12:q+16]!=bytes.fromhex('0b800100')or b[classAt:classAt+len(T)]!=T:
                break
            assert classAt==b.find(T)
            countMap+=1
            C['delayedStringClass']+=1;slots[countMap]+=1
            subsequent=[(lo0,hi0,fs0[1][1])for lo0,hi0,k0,fs0 in bridges[h]if k0=='shortBridge'and fs0[1][1]>classAt]
            allocations.append([h,i,c,apEnd,classAt,countMap,trace,len(subsequent)])
            if not all(u16(b,q0+16)==0x8000+countMap for lo0,hi0,q0 in subsequent):
                refused.append([h,i,c,classAt,countMap,'aliasMismatch'])
                break
            for lo0,hi0,q0 in subsequent:
                C['delayedAlias']+=1
                assert b[q0+12:q0+16]==bytes.fromhex('0b800100')
                spans=[[q0+14,q0+16,'cusProps.advancedPropertyChildPresenceLE16'],[q0+16,q0+18,'cusProps.stringElementLocalClassTagLE16']]
                for d in(-4,-2,2,4):
                    shift['delayedAlias'+str(d)]+=u16(b,q0+16+d)==0x8000+countMap
                for a,z,k in spans:mapped[k]+=z-a
                rows.append([h,i,c,length,hsh,kind,lo0,hi0,'delayedChildAlias',spans])
            break
assert proc.wait()==0
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,delayedSlots=slots,mapped=mapped,shifted=shift,rows=sorted(rows),allocations=sorted(allocations),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
