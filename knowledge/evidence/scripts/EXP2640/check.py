"""Compare complete remaining Definition journal gaps by width and relative fence."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import string
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    d=json.loads(''.join(raw));P=base64.b64decode(d['proof']);Q=base64.b64decode(d['source']);scope=base64.b64decode(d['scope']);derived=d.get('derived',[])
else:
    P=(S/f'EXP2596/{mode}.json.xz').read_bytes()
    Q=(S/'EXP2596/original.json.xz').read_bytes()
    scope=(Path(__file__).parent/'windows.json.xz').read_bytes()
    derived=json.loads(lzma.decompress((Path(__file__).parent/'original.json.xz').read_bytes()))['derived']if mode=='net'else []
assert sha256(P).hexdigest()=={'original':'3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','net':'41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129'}[mode]
assert sha256(Q).hexdigest()=='3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a'
assert sha256(scope).hexdigest()=='112c09c602f73a51a60ae2fc62cd460e157da10d28d7f1670d6a979c04ac4077'
D=json.loads(lzma.decompress(P));W={r[0]:r[1:]for r in D['rows']}
orig={(h,i):(c,a,z,hs,w)for h,c,i,a,z,hs,w,_ in json.loads(lzma.decompress(Q))['rows']}
assert len(W)==(205 if mode=='original'else 939)
scopeRows=json.loads(lzma.decompress(scope));groups=collections.Counter()
for h,i,c,a,z,l,r,n in scopeRows:
    cc,start,end,hs,w=orig[h,i];assert(c,n)==(cc,end)and start<=a<z<=end
    groups[w,a-start,z-start]+=1
assert len(groups)==106 and len(scopeRows)==2572 and sum(r[4]-r[3]for r in scopeRows)==13124
wanted=collections.defaultdict(list)
if mode=='original':
    for w,a,z in sorted(groups):wanted[w].append((a,z))
else:
    for w,a,z,digest,isZero in derived:
        assert (w,a,z)in groups
        wanted[w].append((a,z,digest,isZero))
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Definition)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Definition$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
J=struct.pack('<3H',65535,0,11)+b'uoJournal_c'
pat=bytes(2)+(bytes.fromhex('fffeff00')+bytes(2))*3
C=collections.Counter();by=collections.Counter();obs=collections.defaultdict(collections.Counter);isZero={};shift=collections.Counter();rows=[];fail=[]
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('Definition'));b=base64.b64decode(v)
    cc,ii,a,z,hs,w,old=W.pop(h);assert(cc,ii,z,hs)==(c,i,len(b),sha256(b).hexdigest())and z-a==w
    assert b.count(J)==1 and string(b,b.index(J)+len(J))[0]==a and b[a+45:a+65]==pat
    C['rows']+=1;by[w]+=1;C['tripleShiftTests']+=4
    C['tripleShiftMatches']+=sum(b[a+45+d:a+65+d]==pat for d in(-4,-2,2,4))
    checks=[]
    for l,r,*ref in wanted[w]:
        assert 0<=l<r<=w
        raw=b[a+l:a+r];d=sha256(raw).hexdigest();k=(w,l,r);zero=raw==bytes(r-l)
        if mode=='original':
            obs[k][d]+=1
            isZero[d]=zero
        else:
            want,zeroRef=ref;ok=d==want
            C['tests']+=1;C['matches']+=ok;obs[k]['match']+=ok
            if not ok:fail.append([h,i,c,w,l,r])
            else:assert zero==zeroRef
        for dx in(-4,-2,2,4):
            C['shiftTests']+=1;shift[k]+=sha256(b[a+l+dx:a+r+dx]).hexdigest()==(d if mode=='original'else ref[0])
        checks.append([l,r,d])
    rows.append([h,i,c,len(b),hs,a,z,w,checks])
assert proc.wait()==0 and not W
if mode=='original':
    derived=[]
    for (w,l,r),counts in sorted(obs.items()):
        assert sum(counts.values())==by[w]
        if len(counts)==1:
            digest=next(iter(counts));derived.append([w,l,r,digest,isZero[digest]])
    result=[[w,l,r,len(counts),sum(counts.values())]for(w,l,r),counts in sorted(obs.items())]
else:result=[[w,l,r,counts['match'],by[w]]for(w,l,r),counts in sorted(obs.items())]
print(json.dumps(dict(counts=C,byWidth=by,derived=derived,results=result,shifted=[[w,l,r,n]for(w,l,r),n in sorted(shift.items())],rows=sorted(rows),refused=sorted(fail)),sort_keys=True,separators=(',',':')))
