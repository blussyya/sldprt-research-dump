import argparse,base64,collections,json,lzma,re,struct,subprocess,sys
from pathlib import Path
P=argparse.ArgumentParser()
for k in ('scripts','reader','fixtures','mode'):P.add_argument(k)
p=P.parse_args();S=Path(p.scripts).resolve()
sys.path.insert(0,str(S/'EXP191'));from manager import string,headers,manager
orig=set(json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes())))
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"

R=collections.defaultdict(list)
if p.mode=='original':
 for h,i,c,a,z,l,r,n,k in json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']:
  if l=='cmgrTail.twoUnknownRole' and r=='cmgrHeaderCopy.detailCString':R[h,i].append([c,a,z,n])
W=collections.defaultdict(list)
clocks={(h,i,cfg):at for h,i,c,cfg,order,aa,bb,at,*v in json.loads(lzma.decompress((S/f'EXP1166/{p.mode}-cmgr-clocks.json.xz').read_bytes()))}
for d in json.loads(lzma.decompress((S/f'EXP1240/{p.mode}-clock-prefix.json.xz').read_bytes()))['rows']:
 if d['stampMatches'] and d['detailMatches']:W[d['file'],d['stream']].append(d)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in W])),p.mode],stdout=subprocess.PIPE)




C=collections.Counter();by=collections.Counter();rows=[]
for line in proc.stdout:
 h,c,rr,H=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
 if (h,i) not in W:continue
 hdr=base64.b64decode(next(r[2]for r in rr if r[1].endswith('CMgrHdr2')))
 HH={r[4]:r for r in headers(hdr,c)[0]}
 MM={r[3]:r for r in manager(b)}
 for d in W.pop((h,i)):
  z=d['detailStart']; clock=[(cfg,t)for (hh,ii,cfg),t in clocks.items() if hh==h[:8] and i==ii and (z-t) in (22,30)]
  assert len(clock)==1
  cfg,t=clock[0];a=t+10;k=z-12
  if p.mode=='original':
   q=[r for r in R[h,i]if r[1:3]==[a,z]]
   if not q:continue
   assert q==[[c,a,z,len(b)]]
   R[h,i].remove(q[0])
  assert c==d['code']
  assert HH[cfg][6]==MM[cfg][4]
  s0,s=string(b,k);assert s0==k+4 and not s and b[s0:s0+4]==bytes([255])*4
  q,text=string(b,z);assert q==d['detailEnd'] and q+4==d['stampAt']
  o,_=string(hdr,HH[cfg][0]+4);o,_=string(hdr,o+8);o,_=string(hdr,o+8);o,detail=string(hdr,o)
  assert o==HH[cfg][1] and detail==text
  assert struct.unpack_from('<I',b,q+4)[0]==HH[cfg][5] and HH[cfg][5]!=0
  C['rows']+=1;C['width'+str(z-a)]+=1;by[c]+=1
  fields=[[k,k+4,'firstEmptyCString'],[k+4,k+8,'ffffUnknown']]
  if k>a:
   assert k-a==8 and b[a+4:k]==struct.pack('<I',1)
   C['leadingWordNonzero']+=int.from_bytes(b[a:a+4],'little')!=0
   fields.append([a+4,k,'oneWordUnknown'])
  for dx in (-4,-2,2,4):
   C['shiftTests']+=1
   match=b[k+dx:k+dx+8]==bytes.fromhex('fffeff00ffffffff') and k+dx+12==z
   C['shiftMatches']+=match
   C['shiftRawMatch']+=b[k+dx:k+dx+8]==bytes.fromhex('fffeff00ffffffff')
  rows.append([h,c,i,a,z,sorted(fields)])
assert proc.wait()==0
assert not any(R.values()) and not W
assert C['rows']==(252 if p.mode=='original' else 874)
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
