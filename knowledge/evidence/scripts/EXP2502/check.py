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
  if(faces.length!==6||edges.length!==12||vertices.length!==8||!faces.every(n=>M.get(n.p.surface)?.type==='PLANE')||!edges.every(n=>M.get(n.p.curve)?.type==='LINE'))continue;
  const loops=G.filter(n=>n.type==='LOOP'&&faces.some(f=>f.id===n.p.face)),fins=G.filter(n=>n.type==='FIN'&&loops.some(l=>l.id===n.p.loop));
  const ids=new Set([body,...[region,shells,faces,edges,vertices,loops,fins].flat().map(n=>n.id),...faces.map(n=>n.p.surface),...edges.map(n=>n.p.curve),...vertices.map(n=>n.p.point)]);
  const unresolved=[];for(const n of g.nodes.filter(n=>ids.has(n.index)))for(const sp of g.spans.filter(sp=>sp.node===n.index&&sp.kind==='p')){const v=n.values[sp.label.slice(n.name.length+1)];if(Number.isInteger(v)&&v!==0&&!N.has(v))unresolved.push({id:n.index,field:sp.label,target:v,span:[sp.start,sp.end]});}
  const rawShared=[...faces.flatMap(n=>['next_on_surface','previous_on_surface'].map(key=>physical(N.get(n.id),key))),...edges.flatMap(n=>['next_on_curve','previous_on_curve'].map(key=>physical(N.get(n.id),key)))];
  assert(rawShared.every(q=>q.target===0));
  const directGeometry=G.filter(n=>ids.has(n.id));
  const externalOwn=G.filter(n=>!ids.has(n.id)&&['PLANE','CYLINDER','CONE','SPHERE','TORUS','B_SURFACE','SPUN_SURF','LINE','CIRCLE','ELLIPSE','B_CURVE','POINT','TRIMMED_CURVE','SP_CURVE'].includes(n.type)&&ids.has(n.p.owner));
  assert(!externalOwn.length);
  frameSupplement.push({body,rawShared,directGeometryCount:directGeometry.length});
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
for r in out:
 assert r['existingInventoryControl']==(r['h'] in old)
 assert r['primaryFaces']==sum(k[1] for k in r['bodyFaceCounts'])
 for f in r['frames']:
  G={n['id']:n for n in f.pop('geometry')}
  try:
   t=D['run'](G);f.update(proof_box(G,t),topology=t['topology'],localToleranceStates=t['localToleranceStates'])
   pts=[vec(G[n['p']['point']],'pvec')for n in group(G,'VERTEX')]
   dim=[max(p[i]for p in pts)-min(p[i]for p in pts)for i in range(3)]
   f['dimensionDigest']=hashlib.sha256(json.dumps(sorted(map(str,dim)),separators=(',',':')).encode()).hexdigest()
   planes=group(G,'PLANE');lines=group(G,'LINE')
   unit_frames=sum(sq(vec(k,'normal'))==sq(vec(k,'x_axis'))==1 and not dot(vec(k,'normal'),vec(k,'x_axis')) for k in planes)
   unit_lines=sum(sq(vec(k,'direction'))==1 for k in lines)
   assert unit_frames==len(planes)==6 and unit_lines==len(lines)==12
   m,=[k for k in r['supplement']['frameSupplement'] if k['body']==f['body']]
   m.update(unitPerpendicularPlaneFrames=unit_frames,unitLineDirections=unit_lines,
            exactVolumeRationalM3=str(dim[0]*dim[1]*dim[2]),
            boundaryEvidenceHash=hashlib.sha256(json.dumps({i:t[i]for i in ('shellRoutes','orderedLoops','finiteCarrierBounds','precisionRoster')},sort_keys=True,separators=(',',':')).encode()).hexdigest())
   assert t['localToleranceStates']=={'literalNull':26} and not f['unresolved']
  except Exception:
   bad=[]
   for e in group(G,'EDGE'):
    c=G[e['p']['curve']];a=G[e['p']['fin']];b=G[a['p']['other']]
    for u in (a,b):
     v=G[u['p']['vertex']]; P=vec(G[v['p']['point']],'pvec');o=vec(c,'pvec');d=vec(c,'direction')
     if any(cross(sub(P,o),d)):bad.append([e['id'],v['id']])
   f.update(refusal='literal LINE endpoint incidence',offEdgeVertex=bad);assert bad
extra=[dict(h=r['h'],**r.pop('supplement'))for r in out]
proof=json.dumps(out,sort_keys=True,separators=(',',':'))
assert hashlib.sha256(proof.encode()).hexdigest()=='e858ffbc2119969da6f45052703f667ecad2aa5dc810b4287017567e524abd6e'
assert {r['h'][:8] for r in out if not r['existingInventoryControl'] and any('family' in k for k in r['frames'])}=={'54b05886','d381ebab'}
assert [(r['h'][:8],r['frames'][0]['offEdgeVertex']) for r in out if 'refusal' in r['frames'][0]]==[('a3a44709',[[331,44],[337,278]])]
print(json.dumps({'baselineDigest':hashlib.sha256(proof.encode()).hexdigest(),'rows':out,'supplement':extra},sort_keys=True,separators=(',',':')))
