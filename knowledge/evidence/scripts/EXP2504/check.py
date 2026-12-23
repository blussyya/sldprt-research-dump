from pathlib import Path
import subprocess,json,lzma,hashlib,sys
w=Path(sys.argv[1]).resolve();s=w/'research/knowledge/evidence/scripts';R=w/'reader-7fc7a2e'
allrows=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
inventory=json.loads((s/'EXP2082/inventory.json').read_text())['solids']
old={r['fileSHA256'] for r in inventory}
assert len(inventory)==133
assert {h[:8] for h in old if h[:8] in ('54b05886','a3a44709','d381ebab','1841f3ef')}=={'1841f3ef'}
scope={r['h']:r for r in allrows if r['h'][:8] in ('54b05886','a3a44709','d381ebab','1841f3ef')}
src=r"""
const fs=require('fs'),path=require('path'),z=require('zlib'),assert=require('assert/strict'),{createHash}=require('crypto'),cp=require('child_process');
const [R,S,W]=process.argv.slice(1),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),L=require(S+'/EXP1284/native_selection.cjs').library(R,S),hash=b=>createHash('sha256').update(b).digest('hex');
const scope=JSON.parse(fs.readFileSync(0));
"""+(s/'EXP2356/inspect.inc').read_text()+r"""
const out=[];
for(const f of fs.readdirSync(W,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(path.join(W,f)),h=hash(b),q=scope[h];if(!q)continue;delete scope[h];
 const A=L.archive(b),cfg=q.sel.selected;
 const source=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 const m=JSON.parse(cp.execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify({[h]:{code:A.code,cmgr:source('CMgr'),header:source('CMgrHdr2')}})}))[h];
 assert.deepEqual(L.select(A,m),q.sel);
 const pin=JSON.parse(cp.execFileSync('xz',['-dc',S+'/EXP2271/original.json.xz'],{maxBuffer:32<<20})).find(r=>r.h===h);
 assert(pin&&pin.config===cfg&&pin.code===A.code);
 const names=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));assert.equal(names.length,1);
 assert.equal(A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n)).length,0);
 assert.equal(A.names.filter(n=>/^(?:Contents\/)?Partition$/i.test(n)).length,0);
 assert.equal(q.localKeptFaces,0);assert.equal(q.primaryFaces,q.explicit.faces);
 const sb=A.read(names[0]),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error&&p.out[0]?.kind==='partition'&&p.out.filter(u=>u.kind==='partition').length===1);
 const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 assert.equal(hash(sb),pin.streamDigest);assert.equal(hash(x),pin.digest);
 const G=geometry(x,g),M=new Map(G.map(n=>[n.id,n]));
 const all=L.bodies(g),k=all.filter(b=>b.member===1&&b.type==='solid');assert.equal(k.length,h.startsWith('1841f3ef')?1:2);
 let frames=[],frameSupplement=[];
 const [world,...others]=g.nodes.filter(n=>n.name==='WORLD');assert(world&&!others.length);
 function physical(n,key){const sp=g.spans.find(s=>s.node===n.index&&s.label===n.name+'.'+key&&s.kind==='p');assert(sp&&n.start<=sp.start&&sp.end<=n.end);const a=x.readInt16BE(sp.start),v=a>0?a-1:x.readInt16BE(sp.start+2)*32767-a-1;assert(a!==0&&v===n.values[key]&&sp.end-sp.start===(a>0?2:4));if(!v)assert.equal(a,1);return {node:n.index,field:key,target:v,span:[sp.start,sp.end]};}
 let worldChain=[physical(world,'body')],seen=new Set();
 while(worldChain.at(-1).target){const n=N.get(worldChain.at(-1).target);assert(n.name==='BODY'&&!seen.has(n.index));seen.add(n.index);worldChain.push(physical(n,'next'));}
 assert.deepEqual([...seen].sort((a,b)=>a-b),k.map(b=>b.ptr).sort((a,b)=>a-b));assert.equal(all.length,k.length);
 const backAndOwner=k.map(b=>{const node=N.get(b.ptr),j=[...seen].indexOf(b.ptr),own=physical(node,'owner'),prev=physical(node,'previous');
 assert.equal(own.target,world.index);assert.equal(prev.target,j?[...seen][j-1]:0);return [prev,own];});
 const memberRanges=[];
 const memberRows=k.map(b=>{const hits=g.nodes.filter(n=>n.type===81&&n.values.owner===b.ptr&&String(N.get(N.get(n.values.definition)?.values.identifier)?.values.string?.join?.('')??N.get(N.get(n.values.definition)?.values.identifier)?.values.string)==='BODY_IN_LIGHTWEIGHT_PERM');assert.equal(hits.length,1);
 const n=hits[0],f=n.values.fields.flatMap(id=>N.get(id)?.type===82?[N.get(id)]:[]);assert.equal(f.length,1);assert.deepEqual(Array.from(f[0].values.values),[1]);const v=g.spans.find(p=>p.node===f[0].index&&p.label==='INT_VALUES.values');assert(v&&v.end-v.start===4&&f[0].start<=v.start&&v.end<=f[0].end&&x.readInt32BE(v.start)===1);memberRanges.push([b.ptr,f[0].index,v.start,v.end]);return {body:b.ptr,attribute:n.index,field:f[0].index,owner:physical(n,'owner'),value:1};});
 for(const b of k){
  const body=b.ptr,region=G.filter(n=>n.type==='REGION'&&n.p.body===body),
  shells=G.filter(n=>n.type==='SHELL'&&region.some(r=>r.id===n.p.region));
  const faces=G.filter(n=>n.type==='FACE'&&shells.some(s=>s.id===n.p.shell));
  const edges=G.filter(n=>n.type==='EDGE'&&n.p.owner===body),vertices=G.filter(n=>n.type==='VERTEX'&&n.p.owner===body);
  if(body!==7)continue;
  const loops=G.filter(n=>n.type==='LOOP'&&faces.some(f=>f.id===n.p.face)),fins=G.filter(n=>n.type==='FIN'&&loops.some(l=>l.id===n.p.loop));
  const ids=new Set([body,...[region,shells,faces,edges,vertices,loops,fins].flat().map(n=>n.id),...faces.map(n=>n.p.surface),...edges.map(n=>n.p.curve),...vertices.map(n=>n.p.point)]);
  const unresolved=[];for(const n of g.nodes.filter(n=>ids.has(n.index)))for(const sp of g.spans.filter(sp=>sp.node===n.index&&sp.kind==='p')){const v=n.values[sp.label.slice(n.name.length+1)];if(Number.isInteger(v)&&v!==0&&!N.has(v))unresolved.push({id:n.index,field:sp.label,target:v,span:[sp.start,sp.end]});}
  const rawShared=[...faces.flatMap(n=>['next_on_surface','previous_on_surface'].map(key=>physical(N.get(n.id),key))),...edges.flatMap(n=>['next_on_curve','previous_on_curve'].map(key=>physical(N.get(n.id),key)))];
  const sharedNonNull=rawShared.filter(q=>q.target!==0).length;
  const directGeometry=G.filter(n=>ids.has(n.id));
  const externalOwn=G.filter(n=>!ids.has(n.id)&&['PLANE','CYLINDER','CONE','SPHERE','TORUS','B_SURFACE','SPUN_SURF','LINE','CIRCLE','ELLIPSE','B_CURVE','POINT','TRIMMED_CURVE','SP_CURVE'].includes(n.type)&&ids.has(n.p.owner));
  const externalOwned=externalOwn.map(n=>[n.id,n.type,n.p.owner]);
  frameSupplement.push({body,rawShared,sharedNonNull,externalOwned,directGeometryCount:directGeometry.length});
  frames.push({body,member:b.member,nextBody:M.get(body).p.next,unresolved,geometry:directGeometry});
 }
 out.push({h,cfg,code:A.code,selector:q.sel.why,existingInventoryControl:h.startsWith('1841f3ef'),stream:hash(sb),frame:hash(x),primaryFaces:q.primaryFaces,bodyFaceCounts:k.map(b=>[b.ptr,G.filter(n=>n.type==='FACE'&&M.get(M.get(n.p.shell)?.p.region)?.p.body===b.ptr).length]),otherLocalDirectoryEntries:A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n)).length,allBodies:k.map(b=>b.ptr),worldChain,memberRows,frames,supplement:{backAndOwner,memberRanges,sourceName:names[0],physicalFileBytes:b.length,selection:q.sel,frameSupplement}});
}
assert.equal(Object.keys(scope).length,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
"""
rr=subprocess.run(['node','-e',src,str(R),str(s),str(w/'research')],input=json.dumps(scope),capture_output=True,text=True,check=True)
a=(s/'EXP2356/check.py').read_text();D={};exec(compile(a[:a.index('S=Path(sys.argv[1])')],'check.py','exec'),D)
vec,sub,cross,dot,sq=[D[k] for k in ('vec','dis','cross','dot','sq')]
def sign(x):return (x>0)-(x<0)
def sgn(n):return {'+':1,'-':-1}[n['c']['sense']]
def group(G,t):return [n for n in G.values() if n['type']==t]
def proof_box(G,T):
 pts={n['id']:vec(G[n['p']['point']],'pvec')for n in group(G,'VERTEX')}
 lo=tuple(min(p[i] for p in pts.values()) for i in range(3));hi=tuple(max(p[i] for p in pts.values())for i in range(3))
 assert len(set(pts.values()))==8 and all(a<b for a,b in zip(lo,hi)) and all(all(p[i] in (lo[i],hi[i]) for i in range(3)) for p in pts.values())
 sides=set()
 for l in T['orderedLoops']:
  f=G[l['face']];s=G[l['surface']];n=vec(s,'normal');o=vec(s,'pvec');i,=[i for i in range(3)if n[i]]
  k=-1 if o[i]==lo[i] else 1 if o[i]==hi[i] else 0;assert k and sign(n[i])*sgn(f)*sgn(s)==k
  assert (i,k) not in sides;sides.add((i,k));P=[pts[a['startVertex']] for a in l['fins']]
  assert len(P)==4 and len(set(P))==4 and all(p[i]==o[i] for p in P)
  assert set(P)=={p for p in pts.values() if p[i]==o[i]}
  assert all(sum(x!=y for x,y in zip(p,q))==1 for p,q in zip(P,P[1:]+P[:1]))
  assert sign(dot(cross(sub(P[1],P[0]),sub(P[2],P[1])),n))*sgn(f)*sgn(s)==1
 assert len(sides)==6
 return {'family':'exact outward rectangular box'}

out=json.loads(rr.stdout)
from collections import Counter
proof=[];checks=[]
for r in out:
 assert r['existingInventoryControl']==(r['h'] in old)
 assert r['primaryFaces']==sum(k[1] for k in r['bodyFaceCounts'])
 for f in r['frames']:
  G={n['id']:n for n in f.pop('geometry')}
  assert f['body']==7 and f['member']==1 and r['allBodies']==[2,7]
  edges=group(G,'EDGE');faces=group(G,'FACE')
  row=dict(h=r['h'],cfg=r['cfg'],code=r['code'],stream=r['stream'],frame=r['frame'],body=f['body'],faces=dict(Counter(G[n['p']['surface']]['type']for n in faces)),edges=dict(Counter(G[n['p']['curve']]['type']if n['p']['curve'] else 'NULL' for n in edges)),vertices=len(group(G,'VERTEX')),unresolved=f['unresolved'])
  bad=[];counts=Counter();frameCounts=Counter();precision=Counter();details=[]
  for e in edges:
   c=G.get(e['p']['curve']);a=G[e['p']['fin']];b=G[a['p']['other']]
   assert a['type']==b['type']=='FIN' and b['p']['other']==a['id'] and a['p']['edge']==b['p']['edge']==e['id'] and {a['c']['sense'],b['c']['sense']}=={'+','-'}
   assert c and c['type'] in ('LINE','CIRCLE')
   if c['type']=='LINE':
    frame=sq(vec(c,'direction'))==1
   else:
    u=vec(c,'normal');v=vec(c,'x_axis');rad0,=vec(c,'radius')
    assert sq(u)>0 and rad0>0
    frame=sq(u)==sq(v)==1 and not dot(u,v)
   frameCounts[c['type']+(' exact unit frame' if frame else ' not exact unit frame')]+=1
   for u in (a,b):
    if not u['p']['vertex']: counts['nullEndpoint']+=1;continue
    v=G[u['p']['vertex']]; point=G[v['p']['point']]
    assert v['type']=='VERTEX' and v['p']['owner']==7 and point['type']=='POINT' and point['p']['owner']==v['id']
    P=vec(point,'pvec')
    if c['type']=='LINE':
     o=vec(c,'pvec');d=vec(c,'direction');assert sq(d)>0
     fail=any(cross(sub(P,o),d));k='LINE point miss' if fail else 'LINE exact'
    elif c['type']=='CIRCLE':
     C=vec(c,'centre');n=vec(c,'normal');R,=vec(c,'radius')
     plane=dot(sub(P,C),n)==0;rad=sq(sub(P,C))==R*R
     fail=not(plane and rad);k=f'CIRCLE plane {plane} radius {rad}'
    else:continue
    counts[k]+=1
    if fail:
     bad.append([e['id'],v['id'],k])
     w=D['word'](e,'tolerance');vw=D['word'](v,'tolerance');precision[(w['state'],vw['state'])]+=1
     details.append([e['id'],v['id'],bool(frame),w['state'],vw['state']])
  row.update(counts=dict(counts),misses=bad);proof.append(row)
  checks.append(dict(h=r['h'],body=7,memberRanges=r['supplement']['memberRanges'],backAndOwner=r['supplement']['backAndOwner'],
                     frameCounts=dict(frameCounts),precisionStateCounts=[[*k,n]for k,n in sorted(precision.items())],
                     failuresOnUnitCarriers=sum(d[2]for d in details),failureDetails=details,rawSharedNonNull=r['supplement']['frameSupplement'][0]['sharedNonNull']))
data=json.dumps(proof,sort_keys=True,separators=(',',':'))
assert hashlib.sha256(data.encode()).hexdigest()=='c14596b409949d23d8b8d81dd85e296466aa9e43013331679b5f67fd6123acee'
print(json.dumps({'baselineDigest':hashlib.sha256(data.encode()).hexdigest(),'rows':proof,'supplement':checks},sort_keys=True,separators=(',',':')))
