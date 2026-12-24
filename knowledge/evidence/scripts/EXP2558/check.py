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
  if a==0 and l=='<start>' and r=='configuration.namedNode':R[h,i].append([c,a,z,n])
clocks={(h,i,cfg):(at,copy)for h,i,c,cfg,order,aa,bb,at,copy,*v in json.loads(lzma.decompress((S/f'EXP1166/{p.mode}-cmgr-clocks.json.xz').read_bytes()))}
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,p.reader,p.fixtures,json.dumps(dict(rows=[[h]for h,i in R])),p.mode],stdout=subprocess.PIPE)






import datetime
sys.path.insert(0,str(S/'EXP1166'))
from check_cmgr_alias_and_clock import object_end as hist_object,string as hist_string,u32 as hist_u32
def history(b):
    q=hist_object(b,0)
    n=hist_u32(b,q);q+=4
    assert n<=1000
    rows=[]
    for _ in range(n):
        seconds=hist_u32(b,q+6)
        q,_=hist_string(b,q+10)
        release=hist_u32(b,q)
        q=hist_object(b,q+4)
        n=hist_u32(b,q);q+=4
        assert n<=100
        words=[hist_u32(b,q+4*j)for j in range(n)]
        q+=4*n
        date=words[-1]&0xffffff if words else 0
        rows.append((release,seconds or None,bool(words and words[0]>>24==1),date or None))
    return rows

C=collections.Counter();by=collections.Counter();refused=[];rows=[]
for line in proc.stdout:
 h,c,rr,Hjs=json.loads(line)
 if p.mode=='net' and h in orig:continue
 i,n,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v)
 if p.mode=='original' and (h,i)not in R:continue
 C['streams']+=1
 bound=None
 if p.mode=='original':
  q=R.pop((h,i));assert len(q)==1
  cc,_,bound,n0=q[0];assert cc==c and n0==len(b)
 hh=[r for r in rr if r[1].endswith('CMgrHdr2')]
 try:
  if len(hh)!=1:raise ValueError('header')
  hdr=base64.b64decode(hh[0][2]);HH={r[4]:r for r in headers(hdr,c)[0]}
  mm=manager(b)
  nd=mm[0];a,cfg=nd[0],nd[3]
  assert nd[4]==HH[cfg][6]
 except (AssertionError,IndexError,KeyError,ValueError,UnicodeError,struct.error):
  refused.append([h,c,i,'namedHeader',bound]);C['refusedNamedHeader']+=1;continue
 if bound is not None:assert bound==a
 t,copy=clocks.get((h[:8],i,cfg),(None,None))
 if t is not None and copy is not None:
  C['earlierCopyExists']+=1;continue
 z=a-(10 if c<=9000 else 14 if c==10000 else 18)
 if z not in (139,143,147,199) or z<72:
  refused.append([h,c,i,'width',a]);C['refusedWidth']+=1;continue
 if b[z-72:z-68]!=bytes(4) or b[z-64:z-60]!=bytes(4):
  refused.append([h,c,i,'zeroFence',a]);C['refusedFence']+=1;continue
 hs=[base64.b64decode(r[2])for r in rr if r[1].endswith('History')]
 if len(hs)!=1:
  refused.append([h,c,i,'historyCount',a]);C['refusedHistoryCount']+=1;continue
 H=[(v,int(datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())if t else None,created,day)for v,t,created,day in Hjs]
 try:independent=history(hs[0])
 except (AssertionError,IndexError,struct.error,UnicodeError):
  refused.append([h,c,i,'historyParse',a]);C['refusedHistoryParse']+=1;continue
 if H!=independent or not H:
  refused.append([h,c,i,'historyMismatch',a]);C['refusedHistoryMismatch']+=1;continue
 v,day=struct.unpack_from('<I',b,z-68)[0],struct.unpack_from('<I',b,z-56)[0]
 if v!=H[0][0]:
  refused.append([h,c,i,'releaseNotFirst',a]);C['refusedRelease']+=1;continue
 C['release']+=1;C['releaseDiffersLast']+=v!=H[-1][0]
 C['shiftRelease']+=sum(struct.unpack_from('<I',b,z-68+k)[0]==v for k in(-4,-2,2,4))
 C['laterClockMissing']+=t is None
 C['releaseShiftTests']+=4
 f=[[z-68,z-64,'historyFirstRelease']]
 if day==H[0][3] and day:
  C['pair']+=1;C['dayShiftTests']+=4
  C['shiftDay']+=sum(struct.unpack_from('<I',b,z-56+k)[0]==day for k in(-4,-2,2,4))
  f.append([z-56,z-52,'historyFirstBuildDay'])
 for k in [z-50]+([44]if z==147 else []):
  assert b[k:k+4]==bytes.fromhex('fffeff00') and string(b,k)==(k+4,'')
  C['emptyCString']+=1;C['cstringShiftTests']+=4
  C['shiftCString']+=sum(b[k+d:k+d+4]==bytes.fromhex('fffeff00')for d in(-4,-2,2,4))
  f.append([k,k+4,'emptyUnicodeCString'])
 rows.append([h,c,i,a,z,sorted(f)]);by[c]+=1
assert proc.wait()==0 and not R
assert C['release']==29 if p.mode=='original' else C['release']>0
print(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
