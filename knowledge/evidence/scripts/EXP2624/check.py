"""Check complete name-slot word rosters across earlier counted CusProps lists."""
import base64,collections,json,lzma,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[4]
paths=(2534,2539)
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in paths]
assert tuple(sha256(b).hexdigest()for b in P)=={
    'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),
    'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')
}[mode]
A,B=[json.loads(lzma.decompress(b))for b in P]
D={(r[0],r[1]):r[2:5]for r in A['rows']}
G=collections.defaultdict(list)
for r in B['groupRows']:G[r[0],r[1]].append(r[2:])
F={tuple(r[:2])for r in B['refused']}
def literal(s):return b'\xff\xff\x01\x00'+struct.pack('<H',len(s))+s.encode('ascii')
L=literal('moAdvCusPropList_c');CUT=literal('moCutListPropContainer_c');A0=literal('moAdvCusProp_c')
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:CusProps)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?CusProps$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h,i in G])),'original'],stdout=subprocess.PIPE)
C=collections.Counter();by=collections.Counter();rows=[];refused=[];shift=collections.Counter();singleShift=collections.Counter()
for line in proc.stdout:
    h,c,rr,_=json.loads(line);i,name,v=next(r for r in rr if r[1].endswith('CusProps'));b=base64.b64decode(v)
    if (h,i)not in G:continue
    g=G.pop((h,i));assert D[h,i]==[c,len(b),sha256(b).hexdigest()]
    g.sort(key=lambda x:x[3]);C['streams']+=1
    x=b.index(L)+len(L);stop=b.find(CUT,x);stop=len(b)if stop<0 else stop
    assert b[x+2:x+2+len(A0)]==A0
    later=[a for a in range(x+2,stop-9)if b[a:a+6]==bytes.fromhex('078001000980')and b[a+8:a+10]==bytes.fromhex('0b80')and u16(b,a+6)>0]
    frames=[('literal',None,x,later[0]if later else stop)]+[('short',a,a+6,later[j+1]if j+1<len(later)else stop)for j,a in enumerate(later)]
    expected=[(k,head,a,z)for cc,k,head,a,z,n,pos,V,fields in g]
    assert len(set(expected))==len(expected)and all(row in frames for row in expected)
    if (h,i)in F or expected!=frames:
        C['incompleteGroupCensus']+=1;refused.append([h,i,c,'incompleteGroupCensus',len(frames),len(expected)]);continue
    words=[];groups=[];positions=[]
    for cc,k,head,a,z,n,pos,V,fields in g:
        assert cc==c and u16(b,a)==n and len(pos)==len(V)==n
        shapes=[]
        for p in range(a+2,z-3):
            if b[p:p+3]!=bytes.fromhex('fffeff')or p<8 or u32(b,p-4)not in(9,11,41,43,73):continue
            width=b[p+3];end=p+4+2*width
            if 1<=width<=254 and end+4<=z and b[end:end+4]==bytes(4):shapes.append(p)
        assert shapes==pos
        values=[u32(b,p-8)for p in pos];assert values==V
        words.extend(values);positions.extend(p-8 for p in pos);groups.append([k,head,a,z,n,values==sorted(set(values))])
    C['completeGroupCensus']+=1;C['checkedNameSlots']+=len(words)
    multi=len(g)>1
    kind='multi'if multi else 'single';C[kind+'Streams']+=1
    unique=len(set(words))==len(words);ordered=all(q[-1]for q in groups);full=sorted(words)==list(range(len(words)))and ordered
    C[kind+'DistinctWords']+=unique;C[kind+'AscendingWithinLists']+=ordered;C[kind+'CompleteZeroBasedRoster']+=full
    if not full:
        refused.append([h,i,c,'notCompleteZeroBasedRoster',kind,len(g),len(words),unique,ordered]);continue
    if not multi:
        # A single group is the earlier local ordinal case, not the multi-list rule.
        continue
    C['multiPositiveRows']+=len(words);by[c]+=1
    for dx in(-4,-2,2,4):
        shifted=[u32(b,p+dx)for p in positions]
        shift[dx]+=sorted(shifted)==list(range(len(positions)))
        singleShift[dx]+=sum(v==w for v,w in zip(shifted,words))
    rows.append([h,i,c,len(b),sha256(b).hexdigest(),groups,[[p,v]for p,v in zip(positions,words)]])
assert proc.wait()==0 and not G
print(json.dumps(dict(counts=C,bySaveCode=by,rows=sorted(rows),refused=sorted(refused),shiftedFullRosters=shift,shiftedSingleWordEquals=singleShift),sort_keys=True,separators=(',',':')))
