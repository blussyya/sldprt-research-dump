"""Check literal custom-property archive framing and same-file property-name copies."""
import argparse
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):
    P.add_argument(k)
p=P.parse_args()
S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import headers, string

rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope']))
W={q[0]:q for q in rank['rows']}
rankSHA256=hashlib.sha256(json.dumps(rank['rows'],separators=(',',':')).encode()).hexdigest()
original=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:(?:Contents|docProps)\\/)?(?:CusProps|CMgrHdr2|custom\\.xml)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h in W])),p.mode],stdout=subprocess.PIPE)
names=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','moCutListPropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c','moCusPropStringElem_c','moCusPropMassPropEle_c','moCusPropPRP_c')
def declaration(name):
    return b'\xff\xff\x01\x00'+struct.pack('<H',len(name))+name.encode('ascii')
D={k:declaration(k) for k in names}
def word(b,q):
    return struct.unpack_from('<I',b,q)[0]
def local(e):
    return e.tag.rsplit('}',1)[-1]
def add_spans(spans, a,z,k):
    assert a<z
    spans.append([a,z,'cusProps.'+k])
C=Counter();versions=Counter();classes=Counter();mapped=Counter();shifted=Counter()
rows=[];refused=[];countExceptions=[]
for line in proc.stdout:
    h,c,raw,H=json.loads(line)
    if p.mode=='net' and h in original:
        C['originalOverlap']+=1
        continue
    i,n,v=next(x for x in raw if x[1].endswith('CusProps'))
    b=base64.b64decode(v)
    if p.mode=='original':
        w=W.pop(h)
        assert (i,c,len(b))==tuple(w[k]for k in(1,2,7))
    C['streams']+=1;C['bytes']+=len(b);versions[c]+=1
    found=[]
    for k,t in D.items():
        a=b.find(t)
        while a>=0:
            found.append([a,a+len(t),k])
            a=b.find(t,a+1)
    found.sort()
    assert found and found[0]==[0,len(D['moCusPropMgr_c']),'moCusPropMgr_c']
    C['rootClass']+=1
    rootEnd=found[0][1];spans=[]
    empty=(len(found)==1 and b[rootEnd:]==b'\xff'*4+bytes(len(b)-rootEnd-4) and len(b)-rootEnd in (12,13))
    nonempty=(len(found)>=3 and found[1]==[rootEnd+16,rootEnd+16+len(D['moCusPropContainer_c']),'moCusPropContainer_c'] and found[2]==[found[1][1],found[1][1]+len(D['moFilePropContainer_c']),'moFilePropContainer_c'])
    if nonempty:
        x,y,z,f=struct.unpack_from('<4I',b,rootEnd)
        nonempty=y==1 and z>0 and f==0
    if not(empty or nonempty):
        refused.append([h,i,c,len(b),'rootEnvelope'])
        continue
    C['emptyEnvelope' if empty else 'containerEnvelope']+=1
    C['rootSentinelWord']+=word(b,rootEnd)==0xffffffff
    if empty:
        add_spans(spans,rootEnd,len(b),'rootEmptyEnvelopeUnknown')
    else:
        add_spans(spans,rootEnd,rootEnd+16,'rootContainerEnvelopeUnknown')
        cb=[base64.b64decode(v)for _,n,v in raw if n.endswith('CMgrHdr2')]
        hs=headers(cb[0],c)[0] if len(cb)==1 else []
        C['rosterComparable']+=bool(hs)
        C['rosterEqual']+=z==len(hs)
        if z!=len(hs):
            countExceptions.append([h,i,c,z,len(hs)])
        if len(hs)>1:
            C['multiRoster']+=1;C['multiRosterEqual']+=z==len(hs)
        if z==len(hs):
            for d in(-4,-2,2,4):shifted['rosterWord'+str(d)]+=word(b,rootEnd+8+d)==z
        if x!=0xffffffff:
            C['nonSentinel']+=1
            C['firstWordAnyNumericConfigId']+=x in {r[4]for r in hs}
            C['firstWordNonzeroNumericConfigId']+=x!=0 and x in {r[4]for r in hs}
        if len(found) in (3,4) and all(k in names[:4]for _,_,k in found):
            e0=found[2][1]
            if len(found)==3 and len(b)-e0 in (12,13) and not any(b[e0:]):
                C['fileContainerZeroTail']+=1
                add_spans(spans,e0,len(b),'fileContainerZeroTailUnknown')
            if len(found)==4:
                a0,e1,k=found[3]
                if k=='moCutListPropContainer_c' and a0==e0+4 and not any(b[e0:a0]):
                    C['fileContainerZeroWord']+=1
                    add_spans(spans,e0,a0,'fileContainerZeroWordUnknown')
                if len(b)-e1 in (10,14,15) and not any(b[e1:]):
                    C['cutListContainerZeroTail']+=1
                    add_spans(spans,e1,len(b),'cutListContainerZeroTailUnknown')
    # Literal class declarations are framing only. No property bodies are read by type.
    for a,z,k in found:
        classes[k]+=1
        t=D[k]
        for d in(-4,-2,2,4):
            if a+d>=0:
                shifted['literalDeclaration']+=b[a+d:a+d+len(t)]==t
        add_spans(spans,a,z,'literalClassDeclaration')
    # Match names only, never property values. Restrict XML witness to user-defined properties.
    ds=[base64.b64decode(v)for _,n,v in raw if n.lower().endswith('custom.xml')]
    lists=[(a,z)for a,z,k in found if k=='moAdvCusPropList_c']
    checkedNames=[]
    if lists:
        C['listArchives']+=1
    if lists and len(ds)==1:
        C['xmlArchives']+=1
        xml=ET.fromstring(ds[0])
        ss=[e for e in xml if local(e)=='propertySection' and e.attrib.get('fmtid','').upper().strip('{}')=='D5CDD505-2E9C-101B-9397-08002B2CF9AE']
        assert len(ss)==1
        props=defaultdict(set);dictionary=defaultdict(set);types=defaultdict(set)
        for e in ss[0].iter():
            k=local(e);name=e.attrib.get('name');pid=e.attrib.get('pid','')
            if not name or not pid.isdigit():continue
            if k=='property':
                props[name].add(int(pid))
                typ=e.attrib.get('TypeID','')
                if typ.isdigit():types[name].add(int(typ))
            elif k=='propertyNameDictionaryElement':
                dictionary[name].add(int(pid))
        eligible={name for name,v in props.items()if len(v)==1 and dictionary.get(name)==v}
        C['userDefinedNames']+=len(props);C['dictionaryNames']+=len(eligible)
        begin=lists[0][1]
        for name in sorted(eligible):
            utf=name.encode('utf-16le')
            if not 1<=len(utf)//2<=254:
                C['nameWidthRefused']+=1
                continue
            t=b'\xff\xfe\xff'+bytes([len(utf)//2])+utf
            a=b.find(t,begin)
            seen=0
            while a>=0:
                z=a+len(t)
                seen+=1;C['exactNameOccurrences']+=1
                marker=word(b,a-4)if a>=4 else -1
                if marker not in(9,11,41,43,73) or b[z:z+4]!=bytes(4):
                    C['nameGuardRefused']+=1
                else:
                    end,value=string(b,a)
                    assert (end,value)==(z,name)
                    C['guardedNameOccurrences']+=1
                    for d in(-4,-2,2,4):
                        shifted['nameCString']+=b[a+d:a+d+len(t)]==t
                    pid=next(iter(props[name]))
                    C['leadMatchesXmlPid']+=marker==pid
                    if len(types[name])==1:
                        C['typeComparable']+=1;C['leadMatchesXmlTypeId']+=marker in types[name]
                    add_spans(spans,a,z,'exactUserDefinedPropertyNameCString')
                    checkedNames.append([a,z])
                a=b.find(t,a+1)
            C['namesWithCopy']+=seen>0
    spans.sort()
    assert all(0<=a<z<=len(b)for a,z,k in spans)
    assert all(u[1]<=v[0]for u,v in zip(spans,spans[1:]))
    for a,z,k in spans:
        mapped[k]+=z-a
    rows.append([h,i,c,len(b),hashlib.sha256(b).hexdigest(),spans,sorted(checkedNames)])
assert proc.wait()==0
if p.mode=='original':assert not W
print(json.dumps(dict(rankSHA256=rankSHA256,counts=C,versions=versions,classes=classes,mapped=mapped,shifted=shifted,rows=sorted(rows),refused=sorted(refused),countExceptions=sorted(countExceptions)),sort_keys=True,separators=(',',':')))
