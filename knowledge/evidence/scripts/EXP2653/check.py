"""Check fixed front and terminal bytes of bounded CMgr clock-tail metadata."""
import sys,json,lzma,base64,subprocess,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
P=base64.b64decode(sys.argv[6])if len(sys.argv)>6 and sys.argv[5]=='--base64'else(S/f'EXP2630/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'2973d8dc033cf65e9151a27b1dd16b44069b72255e14dda5952badbdd9cce4c0','net':'ddc9069f68a27035c54c35c2b5c1267a2bac6d0ace1ccb1077584c0b0a08599c'}[mode]
W=collections.defaultdict(list)
for row in json.loads(lzma.decompress(P))['rows']:
    if row[2]in(7000,9000):W[row[0]].append(row)
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CMgr)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CMgr$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();rows=[];by=collections.Counter();shift=collections.Counter()
spec={7000:(108,109,111),9000:(104,105,108,109,110,111,113)}
pins={7000:'709e80c88487a2411e1ee4dfb9f22a861492d20c4765150c0c794abd70f8147c',9000:'10d376c35c98a81efdd894c175e7ced1e8b9f4e05fe49646458a14e6996654db'}
suffix='fe2a9593e74b0cf3dc6d843ebe99abebc749f6fd57cc617ea9b030ea6e46dc04'
prefix='94c3434e19dd554e1e8f8f3787ae692d97f00c8009e118ab04bd4a575d913730'
def ranges(pos):
    out=[]
    for k in pos:
        if out and out[-1][1]==k:out[-1][1]+=1
        else:out.append([k,k+1])
    return out
def front(b,a,c):
    if a<0 or a+max(spec[c])>=len(b):return None
    return sha256(bytes(b[a+x]for x in spec[c])).hexdigest()
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CMgr'));b=base64.b64decode(v);n=len(b);hs=sha256(b).hexdigest()
    for row in W.pop(h):
        hh,ii,cc,nn,hhash,a,z,empty,tailhash=row
        assert(h,i,c,n,hs)==(hh,ii,cc,nn,hhash)and sha256(b[a:z]).hexdigest()==tailhash
        assert sha256(b[a:a+104]).hexdigest()==prefix and a+max(spec[c])<z
        assert front(b,a,c)==pins[c]
        terminal=c==9000 and sha256(b[z-34:z]).hexdigest()==suffix
        C['windows']+=1;C['frontMatches']+=1;C['frontBytes']+=len(spec[c]);C['suffixMatches']+=terminal;C['suffixRefusals']+=c==9000 and not terminal
        by[c,z-a,terminal]+=1
        for dx in(-4,-2,2,4):
            C['frontShiftTests']+=1;shift[c,'frontMask',dx]+=front(b,a+dx,c)==pins[c]
            shift[c,'prefixAndMask',dx]+=sha256(b[a+dx:a+dx+104]).hexdigest()==prefix and front(b,a+dx,c)==pins[c]
            if terminal:
                C['suffixShiftTests']+=1;shift[c,'suffix',dx]+=sha256(b[z-34+dx:z+dx]).hexdigest()==suffix
        fields=[[a+x,a+y,'fixedFrontPatternUnknown']for x,y in ranges(spec[c])]
        if terminal:fields.append([z-34,z,'fixedTerminalCopyUnknown'])
        assert all(a+104<=x<y<=z for x,y,k in fields)and all(u[1]<=v[0]for u,v in zip(fields,fields[1:]))
        rows.append([h,i,c,n,hs,a,z,terminal,fields])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,bySaveCode=[[c,w,m,n]for(c,w,m),n in sorted(by.items())],shifted=[[c,k,d,n]for(c,k,d),n in sorted(shift.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
