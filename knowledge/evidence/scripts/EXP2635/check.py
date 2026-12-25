"""Check the next generic class tag and bounded child forms after a bridge prefix."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P,Q=[base64.b64decode(x)for x in json.loads(''.join(raw))]
else:
    P=(S/f'EXP2634/{mode}.json.xz').read_bytes()
    Q=(S/f'EXP2539/{mode}.json.xz').read_bytes()
assert sha256(P).hexdigest()=={'original':'02169eef262d5f7fc21e3da48d9d5fc30bde9ff1fee0c6170b6d0df438d202b7','net':'81478d36157a6d1e09e69a26b3eab3413e0049665c2ecaf1b2add8431d08888c'}[mode]
assert sha256(Q).hexdigest()=={'original':'5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','net':'f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925'}[mode]
G=collections.defaultdict(list)
for h,i,c,kind,head,at,z,n,*_ in json.loads(lzma.decompress(Q))['groupRows']:G[h,i,c].append((kind,at,z,n))
D=json.loads(lzma.decompress(P));W=collections.defaultdict(list)
for h,i,c,n,hs,source,a,z,x,y in D['rows']:W[h].append([i,c,n,hs,source,a,z,x,y])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def literal(s):return b'\xff\xff\x01\x00'+struct.pack('<H',len(s))+s.encode('ascii')
classes=('moCusPropMgr_c','moCusPropContainer_c','moFilePropContainer_c','suObList','moAdvCusPropList_c','moAdvCusProp_c')
def rootAllocation(b):
    ss=[]
    for k in classes:
        t=literal(k);a=b.find(t)
        if a<0:return None
        ss.append([a,a+len(t),k])
    (r0,r1,_),(c0,c1,_),(f0,f1,_),(s0,s1,_),(l0,l1,_),(p0,p1,_)=ss
    if r0!=0 or r1+16!=c0 or c1!=f0 or s0-f1 not in(0,2)or b[f1:s0]!=bytes(s0-f1):return None
    x,y,z,f=struct.unpack_from('<4I',b,r1)
    if not((x<0x8000 or x==0xffffffff)and y==1 and 0<z<0x8000 and f==0):return None
    if not(s1+2==l0 and b[s1:l0]==b'\x01\x00'and l1+2==p0):return None
    return l1,p1
def counted(b,p,end):
    if p<0 or p+4>end or b[p:p+3]!=bytes.fromhex('fffeff')or b[p+3]==255:return None
    z=p+4+2*b[p+3]
    return z if z<=end else None
EX=literal('moCusPropMassPropEle_c');PAT=bytes.fromhex('ffffffff0100000000000000')
CUT=literal('moCutListPropContainer_c');PRP=literal('moCusPropPRP_c');STR=literal('moCusPropStringElem_c')
C=collections.Counter();rows=[];refused=[];shift=collections.Counter();forms=collections.Counter()
for line in proc.stdout:
    h,c,rr,H=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v);root=rootAllocation(b)
    for ii,cc,n,hs,source,a,z,x,y in W.pop(h):
        assert(i,c,len(b),sha256(b).hexdigest())==(ii,cc,n,hs)and b[x:y]==PAT and EX not in b[a:z]
        C[str(source)+'Frames']+=1
        ranges=[]
        if source==2625 and z-y==2 and b[y:z]==bytes(2)and b.startswith(CUT,z):
            ranges.append([y,z,'terminalZero']);forms[source,'terminalZero']+=1
            for dx in(-4,-2,2,4):C['terminalShiftTests']+=1;shift['terminal'+str(dx)]+=b[y+dx:z+dx]==bytes(2)and b.startswith(CUT,z+dx)
        elif root is None or y<root[1]:
            refused.append([h,i,c,source,a,z,y,'rootSequence']);continue
        elif y+4>z or u16(b,y)!=0x800b:
            refused.append([h,i,c,source,a,z,y,'classTag']);continue
        else:
            typed=any(kind=='literal'and at==root[0]and u16(b,at)==n for kind,at,stop,n in G[h,i,c]) and any(at+2<=y<stop and z<=stop for kind,at,stop,n in G[h,i,c])
            C[str(source)+('LocalTag' if typed else 'FixedTagUnknown')]+=1
            ranges.append([y,y+2,'localTag' if typed else 'fixedTagUnknown'])
            for dx in(-4,-2,2,4):
                C['tagShiftTests']+=1;shift['tag'+str(dx)]+=b[x+dx:y+dx]==PAT and u16(b,y+dx)==0x800b
            lead=u16(b,y+2)
            if source==2625 and z-y==4 and lead==1 and any(b.startswith(t,z)for t in(PRP,STR)):
                ranges.append([y+2,y+4,'oneLead']);forms[source,'literalChildLead']+=1
            elif source==2600 and z-y==8 and lead==0:
                ranges.append([y+2,y+4,'zeroLead']);forms[source,'zeroLead']+=1
            elif source==2600 and lead==1 and y+6<=z-4 and 0x8000<=u16(b,y+4)<0xffff and counted(b,y+6,z-4)==z-4:
                ranges.extend([[y+2,y+4,'oneLead'],[y+4,y+6,'unresolvedTag'],[y+6,z-4,'opaqueCString']])
                forms[source,'oneOpaqueString']+=1
                for dx in(-4,-2,2,4):
                    C['stringShiftTests']+=1;shift['string'+str(dx)]+=counted(b,y+6+dx,z-4)==z-4
            else:forms[source,'unresolvedAfterTag']+=1
        if ranges:rows.append([h,i,c,n,hs,source,a,z,x,y,ranges])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,forms=[[s,k,n]for(s,k),n in sorted(forms.items())],shifted=shift,rows=sorted(rows),refused=sorted(refused)),sort_keys=True,separators=(',',':')))
