"""Frame XML tag syntax without assigning application fields."""
import argparse,base64,collections,gzip,hashlib,json,lzma,re,subprocess,sys
from pathlib import Path
from xml.parsers import expat
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
OR={(h,i):(c,sp,pay)for h,i,c,sp,pay in json.loads(gzip.decompress((S/'EXP276/ranges.json.gz').read_bytes()))}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:ThirdPtyStore\\/)?(?:ThirdPtySTGStore)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst ole=O,digest=b=>createHash('sha256').update(b).digest('hex');\nconst u32=(b,p)=>b.readUInt32LE(p),u16=(b,p)=>b.readUInt16LE(p),FREE=0xffffffff,END=0xfffffffe;\nfunction chain(head, table, max=table.length) {\n  const used = new Set();\n  for (let p=head; p!==END; p=table[p]) {\n    assert(p >= 0 && p < max && p < table.length && !used.has(p));\n    used.add(p);\n  }\n  return [...used];\n}\n\nfunction inner(wrapped) {\n  const b = wrapped.subarray(4);\n  assert.equal(u32(wrapped, 0), b.length);\n  const file = ole.read(b);\n  const unit = 2**u16(b, 30);\n  assert.equal(b.length%unit, 0);\n  const at = x => (x+1)*unit;\n  const words = (p, n) => Array.from({length:n}, (_, i) => u32(b, p+4*i));\n  const spans = [[0, 4, 'length'], [4, 4+unit, 'header']];\n  function put(a, n, kind) {\n    if (n) spans.push([a+4, a+n+4, kind]);\n  }\n  const fatIds = words(76,109);\n  const difat = new Set();\n  for (let j=0, p=u32(b,68); j<u32(b,72); j++) {\n    assert(!difat.has(p));\n    difat.add(p);\n    put(at(p), unit, 'difat');\n    fatIds.push(...words(at(p), unit/4-1));\n    p = u32(b, at(p)+unit-4);\n  }\n  const fat = fatIds.filter(p => p!==FREE).flatMap(p => {\n    put(at(p), unit, 'fat');\n    return words(at(p), unit/4);\n  });\n  const slots = b.length/unit-1;\n  for (const p of chain(u32(b,48), fat, slots)) put(at(p), unit, 'directory');\n  const minifat = u32(b,64) ? chain(u32(b,60), fat, slots).flatMap(p => {\n    put(at(p), unit, 'miniFat');\n    return words(at(p), unit/4);\n  }) : [];\n  const root = file.entries.find(e => e.type===5);\n  const mini = root.size ? chain(root.start, fat, slots) : [];\n  const used = new Set();\n  const payloads = [];\n  for (const ent of file.entries.filter(e => e.type===2)) {\n    const raw = Buffer.from(file.stream(ent));\n    const small = ent.size < 4096;\n    const step = small ? 64 : unit;\n    const xml = raw.subarray(0,5).equals(Buffer.from('<?xml'));\n    const payload = { length:raw.length, xml, sha:digest(raw), chunks:[], xmlBytes:xml ? raw.toString('base64') : null };\n    payloads.push(payload);\n    let n = 0;\n    for (const p of raw.length ? chain(ent.start, small ? minifat : fat,\n                                       small ? Math.ceil(root.size/64) : slots) : []) {\n      if (small) {\n        assert(!used.has(p));\n        used.add(p);\n      }\n      const a = small ? at(mini[Math.floor(p*64/unit)])+(p*64)%unit : at(p);\n      const w = Math.min(step, raw.length-n);\n      assert(w>0 && b.subarray(a,a+w).equals(raw.subarray(n,n+w)));\n      put(a, w, small ? 'miniStream' : 'stream');\n      put(a+w, step-w, 'streamTail');\n      payload.chunks.push([n,n+w,a+4,a+w+4]);\n      n += w;\n    }\n    assert.equal(n, raw.length);\n  }\n  for (let p=0; p<slots; p++) if (fat[p]===FREE) put(at(p), unit, 'freeSector');\n  for (let j=0; j<mini.length; j++) {\n    const a = at(mini[j]);\n    for (let k=0; k<unit; k+=64) {\n      const id = (j*unit+k)/64;\n      if (used.has(id)) continue;\n      if (id*64>=root.size) put(a+k,64,'miniRootTail');\n      else if (minifat[id]===FREE) put(a+k,64,'freeMini');\n    }\n  }\n  spans.sort((x,y)=>x[0]-y[0]);\n  assert.equal(spans[0][0],0);\n  assert.equal(spans.at(-1)[1],wrapped.length);\n  assert(spans.every((row,i)=>row[0]<row[1] && (!i || row[0]===spans[i-1][1])));\n  payloads.sort((x,y)=>x.length-y.length || x.sha.localeCompare(y.sha));\n  return [spans,payloads];\n}\n\n\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:ThirdPtyStore\\/)?ThirdPtySTGStore$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n let innerResult;try{innerResult=inner(b)}catch(e){innerResult=null};const rows=[[all.indexOf(mgr),mgr.name,b.length,innerResult]];\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in OR])),p.mode],stdout=subprocess.PIPE)
def fmt(raw):
 if not raw.startswith(b'<?xml'):return
 a=raw.find(b'?>',5,128)
 if a<0 or not raw[:a+2].isascii():return
 x=expat.ParserCreate()
 counts=collections.Counter();starts=[];ends=[];decl=[]
 def reject(*args):raise ValueError('DTD or entity')
 x.StartDoctypeDeclHandler=reject;x.ExternalEntityRefHandler=reject;x.EntityDeclHandler=reject
 x.XmlDeclHandler=lambda v,e,s:decl.append((v,e,s,x.CurrentByteIndex))
 x.StartElementHandler=lambda *_:(counts.update(['open']),starts.append(x.CurrentByteIndex))
 x.EndElementHandler=lambda *_:(counts.update(['close']),ends.append(x.CurrentByteIndex))
 try:x.Parse(raw,True)
 except (expat.ExpatError,ValueError):return
 if len(decl)!=1 or decl[0][0]!='1.0' or decl[0][3]!=0 or not starts or len(starts)!=len(ends)or starts[0]<a+2:return
 if decl[0][1] is not None and decl[0][1].lower() not in ('utf-8','utf8','us-ascii','ascii'):return
 end=ends[-1]
 if raw[end:end+2]!=b'</':return
 z=raw.find(b'>',end+2)+1
 if z<=end or any(x not in (9,10,13,32)for x in raw[a+2:starts[0]]+raw[z:]):return
 return a+2,starts[0],end,z,len(raw),counts['open']
def lex(raw, frame):
 x=expat.ParserCreate();starts=[];ends=[];attributes=[]
 def reject(*args):raise ValueError('unexpected declaration')
 x.StartDoctypeDeclHandler=reject;x.ExternalEntityRefHandler=reject;x.EntityDeclHandler=reject
 x.StartElementHandler=lambda _,attrs:(starts.append(x.CurrentByteIndex),attributes.append(len(attrs)))
 x.EndElementHandler=lambda *_:ends.append(x.CurrentByteIndex)
 x.Parse(raw,True)
 result=[]
 for j,a in enumerate(starts):
  # Names and attribute syntax are read as generic XML, never their application roles or values.
  n=re.match(rb'<[A-Za-z_:][A-Za-z0-9_.:-]*',raw[a:])
  if n is None:return []
  z=a+n.end();result.append([a,z,'xmlOpenNameSyntax']);attributeCount=0
  while True:
   b=z
   while z<len(raw)and raw[z]in (9,10,13,32):z+=1
   if z>b:result.append([b,z,'xmlTagWhitespace'])
   if raw.startswith(b'/>',z):
    result.append([z,z+2,'xmlEmptyTagDelimiter']);break
   if raw.startswith(b'>',z):
    result.append([z,z+1,'xmlOpenTagDelimiter']);break
   n=re.match(rb'[A-Za-z_:][A-Za-z0-9_.:-]*[ \t\r\n]*=[ \t\r\n]*([\x22\x27])',raw[z:])
   if not n:return []
   e=z+n.end();q=n.group(1);attributeCount+=1
   result.append([z,e,'xmlAttributeLeadSyntax'])
   v=raw.find(q,e)
   if v<0:return []
   result.append([v,v+1,'xmlAttributeQuote']);z=v+1
  if attributeCount!=attributes[j]:return []
 for a in ends:
  if raw.startswith(b'</',a):
   n=re.match(rb'</[A-Za-z_:][A-Za-z0-9_.:-]*[ \t\r\n]*>',raw[a:])
   if not n:return []
   z=a+n.end()
   if a!=frame[2]:result.append([a,z,'xmlChildClosingTagSyntax'])
 # Only whitespace in gaps between externally parsed tags. Do not classify text data.
 result.sort()
 assert all(frame[1]<=a<z<=frame[2]for a,z,k in result)and all(x[1]<=y[0]for x,y in zip(result,result[1:]))
 # Shift controls use exact lexical start positions, not a raw substring match.
 shifts=sum(a+d in starts for a in starts for d in(-4,-2,2,4))
 return result,shifts,4*len(starts),sum(attributes)
C=collections.Counter();by=collections.Counter();rows=[];refused=[];syntax=collections.Counter();xmlRows=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,size,r=rr[0];C['wrappers']+=1
 if r is None:refused.append([h,c,i]);continue
 sp,pay=r;C['closed']+=1;C['payloads']+=len(pay);C['wrapperBytes']+=size;by[c]+=1
 if p.mode=='original':
  expected=OR.pop((h,i));assert c==expected[0] and sp==expected[1] and [[v['length'],v['xml']]for v in pay]==expected[2]
 for v in pay:
  C['payloadBytes']+=v['length'];C['xmlPrefixes']+=v['xml'];row=[h,c,i,v['length'],v['xml'],v['sha'],v['chunks']]
  if v['xml']:
   raw=base64.b64decode(v['xmlBytes']);assert hashlib.sha256(raw).hexdigest()==v['sha']
   a=fmt(raw);C['xmlParsed']+=bool(a);row.append(a)
   if a:
    result=lex(raw,a)
    assert result
    spans,shifted,shiftTests,attributes=result
    C['lexParsed']+=1;C['shiftedStarts']+=shifted;C['shiftTests']+=shiftTests;C['attributeCount']+=attributes
    for start,stop,k in spans:syntax[k]+=stop-start
    xmlRows.append([h,c,i,v['sha'],v['chunks'],a,spans])
    C['xmlDeclarationBytes']+=a[0];C['xmlGapWhitespaceBytes']+=a[1]-a[0];C['xmlClosingTagBytes']+=a[3]-a[2];C['xmlTrailingWhitespaceBytes']+=a[4]-a[3]
    tests=[raw[1:],raw[:a[3]-1],raw+b'X',b'Z'+raw];C['negativeControlsRejected']+=sum(fmt(x) is None for x in tests);C['negativeControls']+=len(tests)
  rows.append(row)
assert proc.wait()==0
if p.mode=='original':assert not OR
print(json.dumps(dict(counts=C,syntax=syntax,byCode=by,rows=sorted(xmlRows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
