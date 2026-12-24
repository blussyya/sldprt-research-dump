"""Check short property lists against document and configuration name dictionaries."""
import argparse
import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode','names','ordinals'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import headers
pins={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062')
}[p.mode]
if p.names==p.ordinals=='-':
    raw=[base64.b64decode(x)for x in json.load(sys.stdin)]
else:
    raw=[Path(x).read_bytes()for x in(p.names,p.ordinals)]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
nameProof,ordinalProof=[json.loads(lzma.decompress(x))for x in raw]
W={r[0]:r for r in nameProof['rows']}
priorCounts={r[0]:r[6]for r in ordinalProof['rows']}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:(?:Contents|docProps)\\/)?(?:CusProps|CMgrHdr2|Config-\\d+-Properties\\.xml)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def local(e):return e.tag.rsplit('}',1)[-1]
def literal(k):return b'\xff\xff\x01\x00'+struct.pack('<H',len(k))+k.encode('ascii')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
classes=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c')
L=literal(classes[4]);A=literal(classes[5]);CUT=literal('moCutListPropContainer_c')
C=Counter();scopes=Counter();by=Counter();mapped=Counter();shift=Counter();rows=[];refused=[];nameRows=[];groupRows=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    _,ii,cc,length,hsh,priorSpans,priorNames=W.pop(h)
    assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hsh)
    C['matchingStreams']+=1
    a0=b.find(L)
    if a0<0:continue
    C['listArchives']+=1
    begin=a0+len(L)
    cfgHeaders=[base64.b64decode(v)for _,n,v in raw if n.endswith('CMgrHdr2')]
    cfg={r[4]:r[6]for r in headers(cfgHeaders[0],c)[0]}if len(cfgHeaders)==1 else {}
    configs=defaultdict(set);configPids=defaultdict(set)
    for j,n,v in raw:
        m=re.search(r'(?:^|/)Config-(\d+)-Properties\.xml$',n,re.I)
        if not m:continue
        cfgId=int(m[1]);C['configXmlStreams']+=1
        if cfgId not in cfg:continue
        C['configXmlScoped']+=1
        root=ET.fromstring(base64.b64decode(v))
        ss=[e for e in root if local(e)=='propertySection'and e.attrib.get('fmtid','').upper().strip('{}')=='D5CDD505-2E9C-101B-9397-08002B2CF9AE']
        C['userDefinedSections']+=len(ss)
        if len(ss)!=1:continue
        prop=defaultdict(set);dictionary=defaultdict(set)
        for e in ss[0].iter():
            k=local(e);name=e.attrib.get('name');pid=e.attrib.get('pid','')
            if not name or not pid.isdigit():continue
            if k=='property':prop[name].add(int(pid))
            elif k=='propertyNameDictionaryElement':dictionary[name].add(int(pid))
        for name,ids in prop.items():
            if len(ids)==1 and dictionary.get(name)==ids:
                configs[name].add(cfgId);configPids[name].update(ids)
    C['configDictionaryNames']+=len(configs)
    known=dict(priorNames);allNames=dict(known);new=[];configMatch={}
    for name,ids in sorted(configs.items()):
        utf=name.encode('utf-16le');width=len(utf)//2
        if not 1<=width<=254:continue
        t=bytes.fromhex('fffeff')+bytes([width])+utf
        a=b.find(t,a0)
        while a>=0:
            z=a+len(t)
            if a>=4 and u32(b,a-4)in(9,11,41,43,73)and b[z:z+4]==bytes(4):
                C['guardedConfigNameMatches']+=1
                configMatch[a]=(set(ids),set(configPids[name]))
                if a in known:
                    assert known[a]==z
                    C['existingDocumentName']+=1
                else:
                    C['additionalConfigName']+=1
                    C['uniqueConfigWitness']+=len(ids)==1
                    C['additionalNameBytes']+=z-a
                    for d in(-4,-2,2,4):
                        shift['name'+str(d)]+=b[a+d:a+d+len(t)]==t
                    assert a not in allNames and not any(a<v and u<z for u,v,k in priorSpans)
                    allNames[a]=z;new.append([a,z,'cusProps.exactConfigurationPropertyNameCString'])
                    nameRows.append([h,i,c,a,z,sorted(ids)])
            a=b.find(t,a+1)
    C['filesWithAdditionalNames']+=bool(new)
    fields=list(new)
    if b[begin+2:begin+2+len(A)]==A:
        C['nonemptyLiteralLists']+=1
        seq=[]
        for k in classes:
            t=literal(k);q=b.find(t);seq.append([q,q+len(t),k])
        (r0,r1,_),(c0,c1,_),(f0,f1,_),(s0,s1,_),(l0,l1,_),(p0,p1,_)=seq
        x,y,z,f=struct.unpack_from('<4I',b,r1)
        root=(r0==0 and r1+16==c0 and c1==f0 and s0-f1 in(0,2)and b[f1:s0]==bytes(s0-f1)and
              s1+2==l0 and b[s1:l0]==b'\x01\x00'and l1+2==p0 and l1==begin and
              (x<0x8000 or x==0xffffffff)and y==1 and 0<z<0x8000 and f==0)
        if not root:
            refused.append([h,i,c,'rootSequence'])
        else:
            C['rootSequence']+=1
            stop=b.find(CUT,begin);stop=len(b)if stop<0 else stop
            short=[]
            for a in range(begin+2,stop-9):
                if b[a:a+6]==bytes.fromhex('078001000980')and b[a+8:a+10]==bytes.fromhex('0b80')and u16(b,a+6)>0:
                    short.append((a,u16(b,a+6)))
            groups=[(begin,u16(b,begin),'literal',None)]+[(a+6,n,'short',a)for a,n in short]
            for idx,(at,count,kind,head)in enumerate(groups):
                bound=short[idx][0]if idx<len(short)else stop
                pts=[(a,z)for a,z in sorted(allNames.items())if at+2<=a<z<=bound]
                shapes=[]
                for a in range(at+2,bound-3):
                    if b[a:a+3]!=bytes.fromhex('fffeff')or a<8 or u32(b,a-4)not in(9,11,41,43,73):continue
                    w=b[a+3]
                    if not 1<=w<=254:continue
                    z=a+4+2*w
                    if z+4<=bound and b[z:z+4]==bytes(4):shapes.append((a,z))
                scopes[kind+'Groups']+=1
                if len(pts)!=count or shapes!=pts:
                    refused.append([h,i,c,at,bound,kind,count,len(pts),len(shapes),'countOrShape'])
                    continue
                scopes[kind+'CountExact']+=1
                scopes[kind+'NameSlots']+=len(pts)
                vals=[u32(b,a-8)for a,z in pts]
                scopes[kind+'ZeroBasedSequence']+=vals==list(range(count))
                scopes[kind+'ConsecutiveSequence']+=bool(vals)and vals==list(range(vals[0],vals[0]+count))
                for a,z in pts:
                    if a in configMatch and len(configMatch[a][1])==1:
                        scopes[kind+'ConfigPidComparable']+=1
                        scopes[kind+'ConfigPidEqual']+=u32(b,a-8)in configMatch[a][1]
                newGroup=[]
                if priorCounts.get(h)==at:
                    C['priorCountConfirmed']+=1
                else:
                    newGroup.append([at,at+2,'cusProps.checkedPropertyNameSlotCountLE16'])
                    scopes[kind+'NewCount']+=1
                if kind=='short':
                    scopes['shortAdditionalConfigNames']+=sum(a not in known for a,z in pts)
                    scopes['shortWithAdditionalNames']+=any(a not in known for a,z in pts)
                    # Three aliases follow the checked root allocation: slots 7, 9, 11.
                    for offset,k,tag in ((0,'objectListLocalClassTagLE16',0x8007),(4,'advancedListLocalClassTagLE16',0x8009),(8,'advancedPropertyLocalClassTagLE16',0x800b)):
                        assert u16(b,head+offset)==tag
                        newGroup.append([head+offset,head+offset+2,'cusProps.'+k])
                        for d in(-4,-2,2,4):
                            shift[k+str(d)]+=u16(b,head+offset+d)==tag
                    for d in(-4,-2,2,4):
                        shift['shortCount'+str(d)]+=u16(b,at+d)==count
                fields.extend(newGroup)
                groupRows.append([h,i,c,kind,head,at,bound,count,[a for a,z in pts],vals,sorted(newGroup)])
    fields.sort()
    assert all(0<=a<z<=len(b)for a,z,k in fields)
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    for a,z,k in fields:
        assert not any(a<v and u<z for u,v,k0 in priorSpans)
        mapped[k]+=z-a
    if fields:
        rows.append([h,i,c,length,hsh,fields]);by[c]+=1
assert proc.wait()==0 and not W
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,listCounts=scopes,mapped=mapped,bySaveCode=by,shifted=shift,rows=sorted(rows),nameRows=sorted(nameRows),groupRows=sorted(groupRows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
