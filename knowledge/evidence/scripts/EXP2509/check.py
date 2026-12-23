from pathlib import Path
import base64,collections,hashlib,json,re,struct,subprocess,sys
w=Path(sys.argv[1]).resolve();mode=sys.argv[2];S=w/'research/knowledge/evidence/scripts'
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP1243'))
from check_display_before_modern_parameter import choices,annotated_views,A,group,trailer
from collections import Counter,defaultdict
def sha(b):return hashlib.sha256(b).hexdigest()
P=defaultdict(list)
previous=json.loads((S/'EXP2280'/f'{mode}.json').read_bytes())
for h,i,c,a,z,u,first,positive,current,shift,rawshift,rf in previous['rows']:
    assert positive and not shift and not rawshift
    P[h,i].append((c,a,z,u,first,rf))
source=r"""
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),z=require('node:zlib');
const [R,ROOT]=process.argv.slice(1).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');
const wanted=new Map();
for(const [h,i]of JSON.parse(fs.readFileSync(0))){if(!wanted.has(h))wanted.set(h,new Set());wanted.get(h).add(i);}
const history=/^(?:(?:Contents\/)?(?:_MO_VERSION_\d+\/)?History)$/i;
const config=/^(?:Contents\/)?Config-\d+$/i,rf=/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/i;
const ok=n=>history.test(n)||config.test(n)||rf.test(n);
(async()=>{
 for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(ROOT,f)),h=crypto.createHash('sha256').update(raw).digest('hex'),want=wanted.get(h);
  if(!want)continue;wanted.delete(h);
  const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
  assert(all);
  function read(e){
   assert(e&&ok(e.name));
   if(o)return Buffer.from(o.stream(e));
   const q=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{info:true,maxOutputLength:Math.max(1,e.size)});
   assert.equal(q.engine.bytesWritten,e.compSize);assert.equal(q.buffer.length,e.size);assert.equal(Z.crc32(q.buffer),e.crc);
   return q.buffer;
  }
  const v=H.saved(all.map(x=>x.name),n=>{assert(history.test(n));const e=all.find(x=>x.name===n);return read(e);}),code=v.version??v.history.at(-1)?.version;
  const rows=all.flatMap((e,i)=>(config.test(e.name)||(rf.test(e.name)&&want.has(i)))?[[i,e.name,read(e).toString('base64')]]:[]);
  assert([...want].every(i=>rows.some(x=>x[0]===i&&rf.test(x[1]))));
  if(!process.stdout.write(JSON.stringify([h,code,rows])+'\n'))await new Promise(r=>process.stdout.once('drain',r));
 }
 assert.equal(wanted.size,0);
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
root=w/('research' if mode=='original' else 'net-source/parts')
r=subprocess.run(['node','-e',source,str(w/'reader-7fc7a2e'),str(root)],input=json.dumps(sorted(P)),capture_output=True,text=True,check=True,timeout=120)
C=Counter();R=[];full=[];tables=[];seen=set()
for h,c,records in map(json.loads,r.stdout.splitlines()):
    assert h not in seen;seen.add(h)
    V={};raws=[];M={}
    for i,n,b0 in records:
        b=base64.b64decode(b0,validate=True);raws.append([i,n,b])
        if not re.search(r'(?:^|/)Config-\d+$',n,re.I):continue
        key=n.casefold();assert key not in M
        M[key]=(i,n,b)
        a=b.find(A)
        if a<2:continue
        try:
            cnt=struct.unpack_from('<H',b,a-2)[0];assert 1<=cnt<=250
            items,p=group(b,a,c,cnt,48)
            ids={r[-1] for r in items}
            kind,z,_=trailer(b,p,c,max(ids),cnt)
            assert kind
        except (AssertionError,IndexError,ValueError,struct.error):
            continue
        matched=[]
        for row in items:
            at=row[3]+85
            assert struct.unpack_from('<I',b,at)[0]==row[-1] and at+4<=row[4]<=row[5]
            matched.append([row[-1],at,at+4])
        V[key]=dict(i=i,ids=ids,rows=matched,table=[a-2,z],form=kind,digest=sha(b))
        tables.append([h,c,i,n,sha(b),[a-2,z],cnt,kind,matched])
    # Match the earlier independently tested table parser exactly.
    old=annotated_views(dict(version=c,streams=[dict(type='Config-N',name=n,data=b)for i,n,b in M.values()]))
    assert old=={k:v['ids']for k,v in V.items()}
    C['configInputs']+=len(M);C['viewTables']+=len(V)
    for i,n,b in raws:
        W=P.pop((h,i),[])
        if not W:continue
        key=n.casefold().removesuffix('-resolvedfeatures')
        for cc,a,z,u,first,rf in W:
            assert cc==c and sha(b)==rf
            x=choices(b,a,z,c,range(1,25001));assert len(x)==1
            m,=x;assert m['releaseAt']==u and m['first']==first
            C['rows']+=1;C['literal']+=m['literal'] is not None
            ids=m['viewIds']
            if not ids:continue
            C['nonempty']+=1;assert len(ids)==1
            for j,q in enumerate(ids):
                at=m['body']+155+4*j;assert a<at<at+4<z and at==first+13
                assert struct.unpack_from('<I',b,at)[0]==q
                own=V.get(key)
                hits=[v[1:]for v in own['rows']if v[0]==q] if own else []
                siblings=[[v['i'],v['digest'],[r[1:]for r in v['rows']if r[0]==q]]for k,v in sorted(V.items()) if k!=key and q in v['ids']]
                shifted=[d for d in (-4,-2,2,4)if own and struct.unpack_from('<I',b,at+d)[0] in own['ids']]
                C['sameCfg']+=bool(hits);C['otherCfg']+=bool(siblings);C['displaced']+=len(shifted)
                if hits:R.append([h,c,i,at])
                full.append(dict(h=h,c=c,i=i,gap=[a,z],rfDigest=rf,offset=[at,at+4],viewId=q,
                    ownConfigPresent=key in M,ownTable=dict(i=own['i'],digest=own['digest'],table=own['table'],rowOffsets=hits) if own else None,
                    siblings=siblings,shifted=shifted))
assert not P
baseline=json.dumps(dict(counts=C,rows=sorted(R)),sort_keys=True,separators=(',',':'))+'\n'
expected={'original':'ecee445899bb43b395df031e2011732430cd337406a3cc4ec4ac66ac0f31fa0f','net':'5dccb1fc551f7dfdc5a7469a796f8cee763ee1a06ef5fbcbbeb5f787f2bde521'}
assert sha(baseline.encode())==expected[mode]
assert len(full)==C['nonempty'] and all(not f['shifted'] for f in full)
print(json.dumps(dict(mode=mode,baselineSHA256=sha(baseline.encode()),counts=dict(C),rows=sorted(full,key=lambda x:(x['h'],x['i'],x['offset'])),
                     tables=sorted(tables)),sort_keys=True,separators=(',',':')))
