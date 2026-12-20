const Z=require('node:zlib');
const endpointOld=JSON.parse(fs.readFileSync(process.env.ENDPOINTS));
const precisionOld=JSON.parse(fs.readFileSync(process.env.PRECISION));
const target='0376487174fb6de90bc45d284800ecb425a989f5621f84fcff42ad8c406f87f9';
const source=fs.readdirSync(ORI,{recursive:true}).sort().filter(n=>/\.sldprt$/i.test(n)).map(n=>path.join(ORI,n)).find(n=>hash(fs.readFileSync(n))===target);
assert(source);
const raw=fs.readFileSync(source),q=proof.get(target);
assert(q?.sel?.selected===0&&q.code===16000);
const M=graph(raw,q),g=M.sourceParsed,N=new Map(g.nodes.map(n=>[n.index,n]));
const category=new Set([5480,5865,8310,8695,9080]);
const A=L.archive(raw), codec={inflate:Z.inflateSync,inflateRaw:Z.inflateRawSync};
const op=A.names.find(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
const ol=A.names.find(n=>/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n));
assert(op&&ol);
const list=P.sections(A.read(op),0,codec).out.filter(x=>x.kind==='partition').slice(0,1).map(x=>['Partition',x,x.start]);
const blob=A.read(ol),magic=Buffer.from(P.GUID);
for(let p=blob.indexOf(magic);p>=4;p=blob.indexOf(magic,p+1)){
 const end=p+blob.readUInt32LE(p-4);
 if(end>blob.length)continue;
 const r=P.sections(blob.subarray(0,end),p-4,codec);
 if(!r.error&&r.out.length===1&&['partition','plain'].includes(r.out[0].kind))list.push(['LocalBodies',r.out[0],p-4]);
}
const rawMap=new Map(),sections=[],atoms=[];
let shift=0;
for(const [stream,x,frameAt] of list){
 const b=Buffer.from(x.body), p=X.parse(b,true);
 if(p.error)continue;
 assert(p.terminated&&p.total===p.consumed);
 const offset=shift,section=sections.length;
 const declared=new Map(p.edits.map(x=>[x.type,new Map(x.fields.map(f=>[f.name,f]))]));
 const spans=new Map(), indices=new Map();
 for(const s of p.spans){
  if(s.label==='node_index')indices.set(s.value,s);
  if(s.node!==undefined){const a=spans.get(s.node)??new Map();a.set(s.label,s);spans.set(s.node,a);}
 }
 sections.push({section,stream,frameAt,expandedLength:b.length,digest:hash(b),littleEndian:p.header.littleEndian});
 for(const n of p.nodes)rawMap.set(n.index+offset,{n,b,section,offset,declared,spans,indices,le:p.header.littleEndian});
 for(const n of L.bodies(p))atoms.push({...n,section,merged:n.ptr+offset});
 shift+=p.nodes.reduce((m,n)=>Math.max(m,n.index),0);
}
assert.deepEqual(sections,precisionOld.sections);
const C={};
function bump(k,v=1){C[k]=(C[k]??0)+v;}
const rawChecked=new Map();
function at(m,n){return m.le?m.b.readInt16LE(n):m.b.readInt16BE(n);}
function decode(m,a){
 const v=at(m,a),w=v>0?2:4;
 assert(v);
 if(v>0)return [v-1,w];
 const hi=at(m,a+2);
 assert(hi>0);
 return [hi*32767-v-1,w];
}
function located(n){
 const m=rawMap.get(n?.index);
 assert(m&&m.n.type===n.type&&m.n.name===n.name);
 assert(m.n.values.node_id===(n.values.section_node_id??n.values.node_id));
 assert(n.values.merge_section==null||n.values.merge_section===m.section);
 const t=m.indices.get(m.n.index), x=decode(m,t.start);
 assert(at(m,m.n.start)===m.n.type&&x[0]===m.n.index&&t.end-t.start===x[1]);
 return m;
}
function ptr(n,f){
 const k=n.index+':'+f;if(rawChecked.has(k))return rawChecked.get(k);
 const m=located(n),s=m.spans.get(m.n.index)?.get(n.name+'.'+f), declared=m.declared.get(n.type)?.get(f);
 if(!s){
  assert(!declared&&!Object.hasOwn(m.n.values,f)&&!Object.hasOwn(n.values,f));
  const r={state:'omitted'};rawChecked.set(k,r);return r;
 }
 assert(s.kind==='p'&&declared?.count===1&&s.start>=m.n.start&&s.end<=m.n.end);
 const [v,w]=decode(m,s.start);
 assert(w===s.end-s.start&&v===m.n.values[f]&&(v?v+m.offset:0)===n.values[f]);
 if(!v)assert(w===2&&at(m,s.start)===1);
 const z={state:v?'nonnull':'null',i:n.values[f],at:s.start,bytes:w,section:m.section};
 rawChecked.set(k,z);bump(n.name+'.'+f+'.'+z.state);return z;
}
function walk(root,types,ownerCheck){
 assert(root.state==='nonnull');
 const out=new Map();
 let i=root.i, prev=0;
 while(i){
  const n=N.get(i);
  if(!n||!types.includes(n.name)||out.has(i)||!ownerCheck(n)||ptr(n,'previous').i!==prev)return {status:'not reciprocal linear',nodes:[...out.keys()],i};
  out.set(i,n);prev=i;i=ptr(n,'next').i;
 }
 return {status:'reciprocal linear',nodes:[...out.keys()]};
}
function sameKeys(xs,ys){return xs.length===ys.size&&xs.every(x=>ys.has(x));}
const fOwners=new Map();
for(const f of g.nodes.filter(n=>n.type===14)){
 const candidate=[f.values.shell,f.values.front_shell].map(x=>N.get(x)?.values.body).filter(x=>category.has(x));
 if(candidate.length)fOwners.set(f.index,candidate[0]);
}
const result=[],exactPositions=new Map(), usedSections=new Set();
for(const id of category){
 const b=N.get(id), old=endpointOld.find(x=>x.body===id),m=located(b);
 assert(b?.name==='BODY'&&b.values.body_type===3&&m.section>=13&&m.section<=17);
 usedSections.add(m.section);
 const body=atoms.find(n=>n.merged===id&&n.section===m.section);
 assert(body?.member===1);
 const extraAtom=body.atom==null?[]:atoms.filter(n=>n.atom===body.atom&&n.merged!==id)
   .map(n=>({section:n.section,rawBody:n.ptr,member:n.member,faceCount:n.faces,sameExpandedDigest:sections[n.section].digest===sections[m.section].digest}));
 const edges=new Set(g.nodes.filter(n=>n.type===16&&n.values.owner===id).map(n=>n.index));
 const verts=new Set(g.nodes.filter(n=>n.type===18&&n.values.owner===id).map(n=>n.index));
 const faces=new Set([...fOwners].filter(([,x])=>x===id).map(([x])=>x));
 assert(faces.size===old.faces.length);
 const points=new Set(),curves=new Set(),surfs=new Set(),fins=new Set(),root={};
 for(const f of ['edge','vertex','boundary_point','boundary_curve','boundary_surface','curve','point','surface'])root[f]=ptr(b,f);
 const wholeFaceSet=new Set();
 for(const f of M.faces.filter(f=>f.body===id)){
  const n=g.nodes.find(n=>n.type===14&&n.values.node_id===f.id);assert(n&&faces.has(n.index));
  wholeFaceSet.add(n.values.node_id);
 }
 assert(old.faces.every(f=>wholeFaceSet.has(f.face)));
 for(const i of edges){
  const e=N.get(i),f=N.get(ptr(e,'fin').i),z=f&&N.get(ptr(f,'other').i),line=N.get(ptr(e,'curve').i);
  assert(f?.type===17&&z?.type===17&&f!==z&&ptr(z,'other').i===f.index&&
      ptr(f,'edge').i===i&&ptr(z,'edge').i===i&&f.values.sense==='+'&&z.values.sense==='-'&&ptr(e,'owner').i===id);
  assert(line?.type===30&&ptr(line,'owner').i===i&&located(line).section===m.section);
  curves.add(line.index);
  assert(ptr(line,'geometric_owner').state==='null');
  assert(ptr(e,'next_on_curve').state==='null'&&ptr(e,'previous_on_curve').state==='null');
  assert([f,z].some(y=>{
   const k=ptr(y,'loop'),l=N.get(k.i);
   return l?.type===15&&faces.has(ptr(l,'face').i);
  }));
  for(const x of [f,z]){
   assert(!fins.has(x.index));fins.add(x.index);
   assert(ptr(x,'curve').state==='null');
   const v=N.get(ptr(x,'vertex').i),p=N.get(ptr(v,'point').i);
   assert(v?.type===18&&p?.type===29&&ptr(v,'owner').i===id&&ptr(p,'owner').i===v.index&&verts.has(v.index));
   assert(located(p).section===m.section);
   points.add(p.index);
  }
 }
 for(const i of faces){
  const f=N.get(i),s=N.get(ptr(f,'surface').i);
  assert(s?.type===50&&ptr(s,'owner').i===f.index);
  assert(ptr(s,'geometric_owner').state==='null');
  for(const role of ['shell','front_shell']){
   const shell=N.get(ptr(f,role).i);assert(shell?.type===13);
   const a=N.get(ptr(shell,'body').i);
   assert(a?.type===12&&a.index===id);
  }
  surfs.add(s.index);
 }
 const rosters={
   edge:walk(root.edge,['EDGE'],n=>ptr(n,'owner').i===id),
   vertex:walk(root.vertex,['VERTEX'],n=>ptr(n,'owner').i===id),
   boundary_curve:walk(root.boundary_curve,['LINE'],n=>edges.has(ptr(n,'owner').i)&&ptr(N.get(ptr(n,'owner').i),'curve').i===n.index),
   boundary_point:walk(root.boundary_point,['POINT'],n=>verts.has(ptr(n,'owner').i)&&ptr(N.get(ptr(n,'owner').i),'point').i===n.index)
 };
 if(root.boundary_surface.state==='nonnull')rosters.boundary_surface=walk(root.boundary_surface,['PLANE'],n=>faces.has(ptr(n,'owner').i)&&ptr(N.get(ptr(n,'owner').i),'surface').i===n.index);
 const targets={edge:edges,vertex:verts,boundary_curve:curves,boundary_point:points,boundary_surface:surfs};
 for(const [role,r] of Object.entries(rosters)){
  r.sameNativeIdentitySet=sameKeys(r.nodes,targets[role]);
  assert(r.status==='reciprocal linear'&&r.sameNativeIdentitySet);
 }
 const reverse={extraCarrierOwner:0,extraPointOwner:0,extraFinEdge:0,extraSharedGeometryOwner:0};
 for(const n of g.nodes){
  if(n.type===17&&edges.has(n.values.edge)&&!fins.has(n.index))reverse.extraFinEdge++;
  if(n.type===29&&verts.has(n.values.owner)&&!points.has(n.index))reverse.extraPointOwner++;
  if([30,31,32,38,133,134,137,184].includes(n.type)&&edges.has(n.values.owner)&&!curves.has(n.index))reverse.extraCarrierOwner++;
  if(n.type===141&&(curves.has(n.values.shared_geometry)||surfs.has(n.values.shared_geometry)))reverse.extraSharedGeometryOwner++;
 }
 for(const j of points){
  const n=N.get(j),m=located(n),s=m.spans.get(m.n.index).get('POINT.pvec');
  assert(s.kind==='v'&&s.end-s.start===24);
  const k=m.b.subarray(s.start,s.end).toString('hex'),v=exactPositions.get(k)??[];
  v.push([id,j]);exactPositions.set(k,v);
 }
 result.push({id,section:m.section,savedMember:body.member,atomFieldPresent:body.atom!==null,sameAtomOtherScopedSection:extraAtom,
   roots:root,rosters,reverse,edges:edges.size,vertices:verts.size,points:points.size,faces:faces.size,primaryLines:curves.size,reciprocalFins:fins.size});
}
assert(usedSections.size===5&&result.reduce((n,r)=>n+r.edges,0)===238);
const duplicates=[...exactPositions.values()].filter(x=>x.length>1);
console.log(JSON.stringify({h:target,code:q.code,selectedConfig:q.sel.selected,sourceSections:sections.filter(x=>usedSections.has(x.section)),
 bodies:result,rawSlotCounts:C,uniquePointWords:exactPositions.size,
 repeatedPointWordsGroups:duplicates.length,distinctPointRecordsInRepeatedGroups:duplicates.reduce((n,x)=>n+x.length,0),
 repeatedPointWordsInOneBody:duplicates.filter(x=>x.length!==new Set(x.map(y=>y[0])).size).length,
 endpointIncidences:476,samePointIdentityAdditionalIncidences:476-result.reduce((n,r)=>n+r.points,0)}));
