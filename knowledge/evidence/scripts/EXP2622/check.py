"""Check alternate generic-property child suffix words against independent name metadata."""
import sys,json,lzma,base64,subprocess,struct,collections
from hashlib import sha256
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve();sys.path.insert(0,str(S/'EXP191'));from manager import string
mode=sys.argv[4]
P=[base64.b64decode(x)for x in sys.argv[5:]]if len(sys.argv)>5 else [(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in (2544,2534,2539)]
assert tuple(map(lambda x:sha256(x).hexdigest(),P))==({'original':('57ee20d46b0dcd0f4dedaddacf57a71bb744b6776cf6602dcc2f16c992b9ca04','5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),'net':('8b441ef996596018b24571cb02dc43606e43d0ffc1dbba8dfde9c2a5fd06a767','8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')}[mode])
A,B,G=[json.loads(lzma.decompress(x))for x in P]
W=collections.defaultdict(list)
for r in A['rows']:W[r[0]].append(r)
base={r[0]:r for r in B['rows']};groups=collections.defaultdict(list)
for r in G['groupRows']:groups[r[0]].append(r)
extra=collections.defaultdict(dict)
for h,i,c,a,z,*_ in G['nameRows']:extra[h][a]=z
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:(?:Contents|docProps)\\/)?(?:CusProps|custom\\.xml)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"


proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
cs=bytes.fromhex('fffeff');C=collections.Counter();counts=collections.Counter();rows=[];shifts=collections.Counter();positive=[];checked=[];innerWitness=collections.Counter();innerRows=[];matchedIds=set();matchedNames=set();comparison=collections.defaultdict(list);allVals=collections.Counter()
def fr(b,a,lo,hi):
 if not lo<=a<a+4<=hi or b[a:a+3]!=cs or b[a+3]==255:return None
 z=a+4+2*b[a+3]
 return(a,z)if z<=hi else None
def local(e):return e.tag.rsplit('}',1)[-1]
for line in proc.stdout:
 h,c,raw,H=json.loads(line);i,name,v=next(r for r in raw if r[1].endswith('CusProps'));b=base64.b64decode(v)
 _,ii,cc,length,hs,spans,names=base[h]
 assert (i,c,len(b),sha256(b).hexdigest())==(ii,cc,length,hs)
 ends=dict(names)|extra[h]
 C['files']+=1
 ds=[base64.b64decode(v)for _,n,v in raw if n.lower().endswith('custom.xml')]
 props=collections.defaultdict(set);dict0=collections.defaultdict(set);types=collections.defaultdict(set)
 if len(ds)==1:
  assert b'<!DOCTYPE'not in ds[0].upper()
  xml=ET.fromstring(ds[0]);ss=[e for e in xml if local(e)=='propertySection'and e.attrib.get('fmtid','').upper().strip('{}')=='D5CDD505-2E9C-101B-9397-08002B2CF9AE']
  if len(ss)==1:
   C['xmlFiles']+=1
   for e in ss[0].iter():
    k=local(e);name=e.attrib.get('name');pid=e.attrib.get('pid','')
    if not name or not pid.isdigit():continue
    if k=='property':
     props[name].add(int(pid));typ=e.attrib.get('TypeID','')
     if typ.isdigit():types[name].add(int(typ))
    elif k=='propertyNameDictionaryElement':dict0[name].add(int(pid))
 intervals={}
 for _,_,_,kind,head,at,bound,n,starts,vals,fields in groups[h]:
  assert len(starts)==len(vals)==n
  for j,(x,y)in enumerate(zip(starts,starts[1:])):
   if x in ends and y in ends:
    k=(ends[x],y-8);assert k not in intervals;intervals[k]=(x,y,j,kind,vals==list(range(n)))
 hist={'historyTime':{int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())for v,t,cr,d in H if t},'historyDay':{d for v,t,cr,d in H if d},'historyRelease':{v for v,t,cr,d in H if v}}
 for hh,ii,cc,n,hs0,kind,lo,hi,src,sp in W.pop(h):
  assert (h,i,c,len(b),hs)==(hh,ii,cc,n,hs0)
  x,y,j,k,ordinal=intervals[lo,hi]
  assert y==hi+8 and ends[x]==lo
  C['intervals']+=1
  fs=[(a,z)for a,z,k0 in sp if k0=='cusProps.boundedOpaqueUnicodeCString'];assert len(fs)==2
  q=fs[1][1];at=q+16
  assert b[q+12:q+16]==bytes.fromhex('0b800100')
  f=fr(b,at+2,lo,hi);g=fr(b,f[1],lo,hi)if f else None
  assert f and g and hi-g[1]==12
  names0=[string(b,t)[1]for t in (x,y)]
  sources=dict(hist)
  for label,name0 in zip(('previous','next'),names0):
   if len(props[name0])==1 and dict0[name0]==props[name0]:
    C[label+'DocumentId']+=1;sources[label+'DocumentId']=props[name0]
    if len(types[name0])==1:sources[label+'DocumentType']=types[name0]
  if ordinal:
   assert struct.unpack_from('<I',b,x-8)[0]==j and struct.unpack_from('<I',b,y-8)[0]==j+1
   C['checkedOrdinals']+=1;sources['previousOrdinal']={j};sources['nextOrdinal']={j+1}
  a=g[1];candidate=struct.unpack_from('<I',b,a)[0]
  # Only an exact document-dictionary name join with an unambiguous ID.
  idNames=[k for k,v in props.items()if candidate and v=={candidate}and dict0[k]==v]
  other=[k for k in idNames if k!=names0[1]]
  if len(idNames)==1:
   C['uniqueCandidateDocumentId']+=1
   for j0,(l,r)in enumerate([*fs,f,g]):
    e,t=string(b,l);assert e==r
    if t==idNames[0]:innerWitness[j0]+=1;innerRows.append([h,i,c,lo,hi,a,a+4,j0,l,r])
  allVals[candidate]+=1
  if 'nextDocumentId'in sources:comparison[h,names0[1]].append((candidate,next(iter(sources['nextDocumentId'])),j,kind,a))
  if candidate and 'nextDocumentId'in sources and candidate in sources['nextDocumentId']:
   matchedIds.add(candidate);matchedNames.add(names0[1])
   C['firstU32NextDocMatch']+=1
   C['alsoOtherDocumentName']+=bool(other)
   C['samePreviousName']+=names0[0]==names0[1]
   if not other and names0[0]!=names0[1]:C['strictDocumentCopy']+=1
   for dx in(-4,-2,2,4):
    if a+dx>=lo and a+dx+4<=hi:
     C['shiftTests']+=1;shifts[dx]+=struct.unpack_from('<I',b,a+dx)[0]==candidate
   if not other and names0[0]!=names0[1]:positive.append([h,i,c,n,hs,lo,hi,x,y,a,a+4,sha256(ds[0]).hexdigest(),kind,j,ordinal])
  elif candidate and any(v=={candidate}and dict0[k]==v for k,v in props.items()):
   C['matchesAnotherDocumentId']+=1
  checked.append([h,i,c,n,hs,lo,hi,a,hi,kind,j,ordinal,'nextDocumentId'in sources,'previousDocumentId'in sources])
  for width,fmt in ((2,'<H'),(4,'<I')):
   for off in range(0,12-width+1,2):
    v=struct.unpack_from(fmt,b,a+off)[0];C['wordTests']+=1
    for key,ss in sources.items():
     if v and v in ss:counts[str(width),off,key]+=1;rows.append([h,i,c,lo,hi,a,off,width,key])
assert proc.wait()==0 and not W
C['distinctPositiveIds']=len(matchedIds);C['distinctPositiveNames']=len(matchedNames);C['distinctCandidateWords']=len(allVals);C['mostCommonCandidateCount']=max(allVals.values())
for key,R in comparison.items():
 if len(R)<2:continue
 C['repeatedNameGroups']+=1
 if any(v==pid for v,pid,*_ in R):
  C['repeatedNamePositiveGroups']+=1
  if all(v==pid for v,pid,*_ in R):C['allRepeatedNameMatch']+=1
  else:C['mixedRepeatedNameMatch']+=1
  if len({r[2]for r in R})>1:C['differentOrdinalRepeatedName']+=1
print(json.dumps(dict(counts=C,matches=[[int(w),o,k,n]for(w,o,k),n in sorted(counts.items())],rows=sorted(rows),positive=sorted(positive),checked=sorted(checked),shifted=shifts,innerWitness=innerWitness,innerRows=sorted(innerRows)),sort_keys=True,separators=(',',':')))
