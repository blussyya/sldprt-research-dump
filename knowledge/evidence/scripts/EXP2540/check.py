"""Extend the checked CusProps framing to both literal and short counted lists."""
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
for k in ('scripts','reader','fixtures','mode','names','strings','terminal','lists'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777','59570ff4dde7a14bdb63d61b26c7c3639a414703583711d714b6ddf39f1c464a','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0','e41f4e6079115734be08f8f47bd80613f591a9474918afe9e4a9a0c2e1fc3487','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')
}[p.mode]
if (p.names,p.strings,p.terminal,p.lists)==('-','-','-','-'):
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in(p.names,p.strings,p.terminal,p.lists)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,stringProof,terminalProof,listProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']}
groups=defaultdict(list);addedNames=defaultdict(dict)
for r in listProof['groupRows']:groups[r[0]].append(r)
for h,i,c,a,z,ids in listProof['nameRows']:addedNames[h][a]=z
oldStrings={(r[0],r[1],r[5],r[6]):r[-1]for r in stringProof['rows']}
oldTerminal={(r[0],r[1],r[5],r[6]):r[-1]for r in terminalProof['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in groups])),'original'],stdout=subprocess.PIPE)
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
M=literal('moCusPropMassPropEle_c');T=literal('moCusPropStringElem_c');CUT=literal('moCutListPropContainer_c')
AP=literal('moAdvCusProp_c')
prefix=bytes.fromhex('fffeff')
def frame(b,a,lo,hi):
    if a<lo or a+4>hi or b[a:a+3]!=prefix or b[a+3]==255:return None
    z=a+4+2*b[a+3]
    return (a,z)if z<=hi else None
def read16(b,a):return struct.unpack_from('<H',b,a)[0]
C=Counter();types=Counter();mapped=Counter();shift=Counter();rows=[];refused=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,oldSpans,nameRows=W[h]
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    ends=dict(nameRows)|addedNames[h]
    heads={r[4]for r in groups[h]if r[3]=='short'}
    apEnd=b.find(AP)+len(AP)
    immediate=b[apEnd:apEnd+2]==b'\x01\x00'and b[apEnd+2:apEnd+2+len(T)]==T
    localPair=set()
    C['matchingStreams']+=1
    for hh,ii,cc,kind,head,countAt,bound,count,starts,vals,fields0 in groups[h]:
        assert(h,i,c)==(hh,ii,cc)and len(starts)==count
        C['groups']+=1;bridgeSources=[]
        for a,nextA in zip(starts,starts[1:]):
            lo=ends[a];hi=nextA-8;C['intervals']+=1
            if b.find(M,lo,hi)>=0:
                C['excludedLiteralClass']+=1
                continue
            fs=[r for q in range(lo,hi-3)if(r:=frame(b,q,lo,hi))]
            if len(fs)!=3:continue
            (a0,z0),(a1,z1),(a2,z2)=fs
            if not(a0==lo+4 and a1==z0 and z2==hi and a2>=z1 and b[lo:lo+4]==bytes(4)):continue
            w=a2-z1
            if b[z1+12:z1+16]!=bytes.fromhex('0b800100'):continue
            if w==43 and b[z1+16:a2]==T:
                k='literalBridge'
            elif w==18:
                child=read16(b,z1+16)
                if not(0x8000<=child<0xffff and child!=0x800b and b.find(T,0,z1)>=0):continue
                k='shortBridge';localPair.add(child)
            else:continue
            bridgeSources.append(z1)
            C['acceptedThreeFrames']+=1
            key=(h,i,lo,hi)
            if key in oldStrings:
                expected=[(a,z)for a,z,k0 in oldStrings.pop(key)]
                assert expected==fs
                C['existingThreeFrames']+=1
                continue
            C['newThreeFrames']+=1;types[kind,k]+=1
            spans=[[a,z,'cusProps.boundedOpaqueUnicodeCString']for a,z in fs]
            spans.append([z1+12,z1+14,'cusProps.advancedPropertyLocalClassTagLE16'])
            if k=='shortBridge'and immediate:
                assert child==0x800d
                spans.append([z1+16,z1+18,'cusProps.stringElementLocalClassTagLE16'])
                C['newStringElementTag']+=1
            for a,z in fs:
                for d in(-4,-2,2,4):
                    r=frame(b,a+d,lo,hi)
                    shift['string'+str(d)]+=r is not None and r[1]==z
            for d in(-4,-2,2,4):
                shift['advancedTag'+str(d)]+=read16(b,z1+12+d)==0x800b
                if k=='shortBridge'and immediate:shift['childTag'+str(d)]+=read16(b,z1+16+d)==0x800d
            spans.sort()
            for a,z,k0 in spans:mapped[k0]+=z-a
            rows.append([h,i,c,length,hsh,kind,lo,hi,k,spans])
        if not starts:continue
        lo=ends[starts[-1]];hi=bound;C['terminalGroups']+=1
        if b.find(M,lo,hi)>=0:continue
        fs=[r for q in range(lo,hi-3)if(r:=frame(b,q,lo,hi))]
        if len(fs)!=2:continue
        (a0,z0),(a1,z1)=fs;w=hi-z1
        if not(a0==lo+4 and a1==z0 and b[lo:lo+4]==bytes(4)):continue
        if hi==len(b)and w==22:k='eof'
        elif hi in heads and w==12 and b[hi:hi+6]==bytes.fromhex('078001000980'):k='shortList'
        elif w==14 and b[hi:hi+len(CUT)]==CUT:k='literalCutList'
        else:continue
        matches=sorted(q for q in bridgeSources if b[q:q+12]==b[z1:z1+12])
        if not matches or b[z1:hi]!=struct.pack('<III',0xffffffff,1,0)+bytes(w-12):continue
        C['acceptedTerminal']+=1
        key=(h,i,lo,hi)
        if key in oldTerminal:
            prior=oldTerminal.pop(key)
            assert [(a,z)for a,z,k0 in prior[:2]]==fs and prior[-1][:2]==[z1,hi]
            C['existingTerminal']+=1
            continue
        C['newTerminal']+=1;types[kind,k]+=1
        spans=[[a,z,'cusProps.boundedFinalOpaqueUnicodeCString']for a,z in fs]
        spans.append([z1,hi,'cusProps.boundedTerminalEnvelopeUnknown'])
        for a,z in fs:
            for d in(-4,-2,2,4):
                r=frame(b,a+d,lo,hi)
                shift['string'+str(d)]+=r is not None and r[1]==z
        for a,z,k0 in spans:mapped[k0]+=z-a
        rows.append([h,i,c,length,hsh,kind,lo,hi,k,spans])
    assert len(localPair)<=1
assert proc.wait()==0 and not oldStrings and not oldTerminal
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,kinds={a+'/'+b:n for(a,b),n in types.items()},mapped=mapped,shifted=shift,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
