"""Compare the saved journal name with independently bounded document names."""
import base64,collections,json,lzma,ntpath,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve();mode=sys.argv[4]
sys.path.insert(0,str(S/'EXP191'));from manager import headers,string
sys.path.insert(0,str(S/'EXP210'));from header_logs import read
if len(sys.argv)>5 and sys.argv[5]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    P=[base64.b64decode(v)for v in json.loads(''.join(raw))]
else:P=[(S/f'EXP{n}/{mode}.json.xz').read_bytes()for n in(2596,2531)]
assert tuple(sha256(b).hexdigest()for b in P)=={
    'original':('3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','c8fb7de4bae8fb72f25c96b0fa74c1498f598bfb3db9b5d51494c5bbe7c3d8ac'),
    'net':('41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129','c090dc73dcf9534e01eb41476aa005deb3b2c86a9c2dbf75edcf8c64831ee73f')
}[mode]
A,B=[json.loads(lzma.decompress(x))for x in P];W={r[0]:r[1:]for r in A['rows']};L=collections.defaultdict(list)
for h,i,c,a,z,n,j,count,kind,*_ in B['rows']:
    if kind=='document':L[h].append([i,c,n,j,z])
node="'use strict';\nconst fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');\nconst {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');\nconst [R,ROOT,ATLAS]=process.argv.slice(1).map(x=>path.resolve(x));\nconst Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');\nconst appropriate=/^(?:(?:Contents\\/)?(?:Definition|Header2|CMgr|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;\nconst net=process.argv[4]==='net';\nconst wanted=new Set(JSON.parse(process.argv[3]).rows.map(r=>r[0]));\nconst seen=new Set();\n(async()=>{\nfor(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){\n if(!/\\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;\n const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');\n if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);\n const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);\n if(!all)continue;\n const mgr=all.find(x=>/^(?:Contents\\/)?Definition$/i.test(x.name));\n if(!mgr)continue;\n const saved=all.filter(x=>appropriate.test(x.name));\n const named=new Map(saved.map(x=>[x.name,x]));\n function read(e){\n  assert(e&&appropriate.test(e.name));\n  if(o)return Buffer.from(o.stream(e));\n  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});\n  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;\n }\n const b=read(mgr);\n const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;\n if(!code)continue;\n const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);\n if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\\n'))await new Promise(r=>process.stdout.once('drain',r));\n}\n})().catch(e=>{console.error(e);process.exitCode=1;});\n"
proc=subprocess.Popen(['node','-e',node,sys.argv[2],sys.argv[3],json.dumps(dict(rows=[[h]for h in W])),'original'],stdout=subprocess.PIPE)
J=struct.pack('<3H',65535,0,11)+b'uoJournal_c'
C=collections.Counter();eligible=collections.Counter();exact=collections.Counter();stem=collections.Counter();distinct=collections.defaultdict(set);shift=collections.Counter();rows=[];journalHashes=collections.Counter();journalLengths=collections.Counter();firstName=None;knownLiteral=collections.Counter()
BAD=(AssertionError,ValueError,UnicodeError,IndexError,struct.error)
def base(s):return ntpath.splitext(ntpath.basename(s))[0]
for line in proc.stdout:
    h,c,rr,H=json.loads(line);D={n.rsplit('/',1)[-1]:(i,base64.b64decode(v))for i,n,v in rr};i,b=D['Definition']
    cc,ii,a,z,hs,w,old=W.pop(h);assert(c,i,len(b),sha256(b).hexdigest())==(cc,ii,z,hs)
    assert b.count(J)==1;start=b.index(J)+len(J);end,name=string(b,start);assert end==a
    C['checkedJournals']+=1;C['nonemptyJournal']+=bool(name)
    if not name:continue
    encoded=b[start:end];journalHashes[sha256(encoded).hexdigest()]+=1;journalLengths[end-start]+=1
    if firstName is None:firstName=encoded
    C['sameAsFirstJournal']+=encoded==firstName
    for k in ('Journal','journal','uoJournal_c'):
        knownLiteral[k]+=name==k
    C['journalHasDirectory']+=bool(ntpath.dirname(name));C['journalHasPartSuffix']+=name.casefold().endswith('.sldprt')
    sources=collections.defaultdict(list)
    if 'Header2'in D:
        j,Hb=D['Header2']
        try:p0,le,logs,spans=read(Hb,c)
        except BAD:C['headerReadRefused']+=1
        else:
            for x,y,k in spans:
                if k!='fileDefinitionString':continue
                end0,t=string(Hb,x);assert end0==y
                if t:sources['headerFileDefinitionString'].append([j,x,y,t,Hb])
    if h in L:
        assert 'CMgr'in D;j,M=D['CMgr']
        for jj,cc,nn,x,y in L[h]:
            assert (j,c,len(M))==(jj,cc,nn)
            q,t=string(M,x);assert q==y and t.endswith('@User Generated')
            t=t.removesuffix('@User Generated')
            if t:sources['cmgrDocumentOwnerPrefix'].append([j,x,y,t,M])
    if 'CMgrHdr2'in D:
        j,HH=D['CMgrHdr2']
        try:rr0,_=headers(HH,c)
        except BAD:C['configurationHeaderReadRefused']+=1
        else:
            for r in rr0:
                x=r[0]+4;y,t=string(HH,x);assert t==r[6]
                if t:sources['configurationNameControl'].append([j,x,y,t,HH])
    for k,V in sorted(sources.items()):
        eligible[k]+=1
        E=[q for q in V if q[3]==name]
        N=[q for q in V if base(q[3])==base(name)and base(name)]
        if E:exact[k]+=1
        if N:stem[k]+=1
        if not(E or N):continue
        distinct[k].add(sha256(name.encode('utf-16le')).hexdigest())
        for j,x,y,t,data in N:
            # Reparse the complete shifted CString before comparing its stem.
            C['shiftTests']+=4
            for dx in(-4,-2,2,4):
                if data[x+dx:x+dx+3]!=bytes.fromhex('fffeff'):continue
                try:q,v=string(data,x+dx)
                except BAD:continue
                if k=='cmgrDocumentOwnerPrefix':v=v.removesuffix('@User Generated')
                shift[k]+=q==y and base(v)==base(name)
        rows.append([h,i,c,len(b),hs,start,end,k,len(E),len(N),[[q[0],q[1],q[2]]for q in N]])
assert proc.wait()==0 and not W
print(json.dumps(dict(counts=C,eligible=eligible,exact=exact,stem=stem,distinctMatches={k:len(v)for k,v in distinct.items()},shifted=shift,distinctJournalEncodings=len(journalHashes),mostCommonJournalCount=max(journalHashes.values(),default=0),singleJournalDigest=next(iter(journalHashes))if len(journalHashes)==1 else None,journalLengths=journalLengths,knownLiteral=knownLiteral,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
