'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,checked]=process.argv.slice(2).map(x=>p.resolve(x));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,sub=(a,b)=>a.map((v,k)=>v-b[k]),dist=(a,b)=>Math.hypot(...sub(a,b)),dot=(a,b)=>a.reduce((s,v,k)=>s+v*b[k],0);
const K=JSON.parse(fs.readFileSync(checked));
let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!f.toLowerCase().endsWith('.sldprt')||f.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(b).digest('hex');
  if(h!==K.part||found)continue;
  found=true;
  const file=streams(b),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  const a=Buffer.from(file[s.name]),R=a.readDoubleLE(K.scalar),p0=K.centre;
  if(R!==K.radius||s.type!=='Config-N-ResolvedFeatures')throw Error('wrong measured radius or stream');
  if(!a.subarray(p0,p0+24).equals(a.subarray(p0+24,p0+48)))throw Error('radius vector repeat');
  const coord=[0,8,16].map(q=>a.readDoubleLE(p0+q));
  const P=sections(file[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  const earlier=K.selection.map(x=>{
   const ref=a.readUInt16LE(x[0]+88);
   if(ref!==x[5])throw Error('wrong archived reference');
   return ref;
  });
  const out=[],surfaces=new Map();
  function measure(parsed,state,section){
   const atoms=new Map(),mod=new Map(),nodes=new Map(parsed.nodes.map(x=>[x.index,x]));
   for(const n of parsed.nodes){
    if(n.type!==81)continue;
    const D=nodes.get(n.values.definition),key=nodes.get(D?.values?.identifier)?.values?.string;
    if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
    const v=n.values.fields.flatMap(i=>nodes.get(i)?.type===82?Array.from(nodes.get(i).values.values):[]);
    if(v.length===1)(key==='ATOM_ID_2001'?atoms:mod).set(n.values.owner,v[0]);
   }
   const nd=parsed.nodes.filter(x=>x.type===16);
   const alias=['index','node_id','section_node_id'].map(k=>earlier.filter(id=>nd.some(x=>(k==='index'?x.index:x.values[k])===id)).length);
   const rawBodies=parsed.nodes.filter(x=>x.type===12);
   let M;
   try{if(topology(parsed).errors.length)throw Error('bad topology');M=build(parsed);}catch(e){out.push([state,section,'unsupported',rawBodies.length,alias]);return;}
   if(state===6997||state===6998)surfaces.set(state,{M,atoms,mod});
   const cyl=[],circle=[], radii={}, adjusted=[-2,2].map(k=>[0,8,16].map(j=>a.readDoubleLE(p0+k+j)));
   for(const f of M.faces){
    const q=f.surface;
    if(q.type==='cylinder'&&Math.abs(q.r-R)<=T){
     const v=sub(coord,q.p),w=dot(v,q.a),err=Math.hypot(...v.map((x,j)=>x-w*q.a[j]));
     if(!radii[mod.get(f.body)])radii[mod.get(f.body)]=0;
     radii[mod.get(f.body)]++;
     if(err<=T)cyl.push([f.id,atoms.get(f.body),mod.get(f.body),err]);
    }
   }
   let shiftedCentreMatches=0;
   for(const e of M.edges.values()){
    let c=e.curve;while(c.type==='trimmed')c=c.basis;
    if(c.type!=='circle'||Math.abs(c.r-R)>T)continue;
    const err=dist(c.c,coord);
    shiftedCentreMatches+=adjusted.filter(v=>dist(v,c.c)<=T).length;
    if(err<=T){
     const ff=M.faces.filter(f=>f.loops.some(l=>l.coedges.some(k=>k.edge===e.id)));
     circle.push([e.id,err,ff.map(f=>[f.id,atoms.get(f.body),mod.get(f.body)])]);
    }
   }
   out.push([state,section,rawBodies.map(v=>[v.index,atoms.get(v.index),mod.get(v.index)]),alias,cyl,circle,radii,shiftedCentreMatches]);
  }
  for(const [j,s] of P.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('native parse');
   measure(parsed,'final',j);
   const n=P.out[j+1];
   if(n?.kind==='deltas'){
    const q=delta(Buffer.from(n.body),{bytes,parsed},X,(g,live)=>measure({...parsed,nodes:[...live.values()]},g.id,j));
    if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay');
   }
  }
  const edgeWitness=compareInputs(surfaces,R);
  const assigned=edgeWitness.rows.flatMap(x=>x[1]).map(x=>x[0]);
  const pre=surfaces.get(6998).M;
  const ids=[new Set(assigned),new Set(assigned.map(i=>pre.edges.get(i).displayId))];
  const words=K.namedEdges.map(q=>a.readUInt32LE(q[0]+18));
  const aliases=ids.map(set=>[words.filter(w=>set.has(w)).length,words.filter(w=>set.has(w&0xffff)).length]);
  const earlierPost=out.filter(r=>r[0]===6997);
  const earlierPre=out.filter(r=>r[0]===6998);
  if(earlierPost.length!==1||earlierPre.length!==1)throw Error('missing adjacent fillet states');
  const [after]=earlierPost,[before]=earlierPre;
  const [[,,lastAfter]]=after[2],[[,,lastBefore]]=before[2];
  if(lastAfter!==K.feature||lastBefore!==373||after[2][0][1]!==115||before[2][0][1]!==115)
   throw Error('wrong native fillet owners');
  if(after[6][K.feature]!==44||Object.keys(before[6]).length||after[4].length!==1||after[5].length!==1)
   throw Error('native matching centre is not unique');
  const [[face,atom,mod,err]]=after[4];
  const [[circle,curveError,incidence]]=after[5];
  if(err||curveError||atom!==115||mod!==K.feature||!incidence.some(x=>x[0]===face))
   throw Error('native centre does not bind the measured cylinder and circle');
  const [witness]=edgeWitness.rows.filter(q=>q[0]===face);
  if(witness[1].length!==1||edgeWitness.counts.uniqueInputEdges!==44||
     edgeWitness.counts.shiftedPlaneMatches||out.some(r=>r.length===8&&r[7]>0))
   throw Error('fillet input controls failed');
  if(aliases.flat().some(Boolean))throw Error('unexpected raw word aliases');
  const final=out.find(r=>r[0]==='final');
  if(final[2][0][1]!==112||final[6][330]!==70)throw Error('unexpected final owned radii');
  const result={states:out,edgeWitness,aliases,
     centreWitness:{state:6997,atom,modifier:mod,cylinder:face,circle,
                    predecessor:witness[1][0][0],displayReference:K.displayReference},
     maxAxialResidualMetres:Math.max(...edgeWitness.rows.map(([,[[id,mod,overlap,postSpan,preSpan]]])=>
                         Math.max(postSpan-overlap,preSpan-overlap)))};
  if(result.maxAxialResidualMetres>T)throw Error('fillet axis spans differ');
  console.log(JSON.stringify(result,null,2));
 }
}
if(!found)throw Error('missing fixture');


function compareInputs(states,R){
 const post=states.get(6997),pre=states.get(6998);
 const E=1e-10;
 const result={},rows=[],failures=[];
 const add=(k,n=1)=>{result[k]=(result[k]??0)+n;};
 const planes=(A,B,shift=0)=>Math.abs(Math.abs(dot(A.n,B.n))-1)<=E&&Math.abs(dot(sub(B.p,A.p),A.n)-shift)<=T;
 const basis=e=>{let c=e.curve;while(c?.type==='trimmed')c=c.basis;return c;};
 const incidence=({M})=>{
  const I=new Map();
  for(const f of M.faces)for(const l of f.loops)for(const c of l.coedges){
   if(!I.has(c.edge))I.set(c.edge,new Set());
   I.get(c.edge).add(f);
  }
  return I;
 };
 const ii=incidence(post),jj=incidence(pre);
 for(const f of post.M.faces){
  const S=f.surface;
  if(S.type!=='cylinder'||post.mod.get(f.body)!==383||Math.abs(S.r-R)>T)continue;
  add('cylinders');
  const edgeIds=new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
  const neighbor=new Set([...edgeIds].flatMap(i=>[...ii.get(i)]).filter(g=>g.id!==f.id));
  const fam=[...neighbor].map(g=>g.surface.type).sort().join('/');
  add('neighborTypes:'+fam);
  const tangent=[...neighbor].filter(g=>g.surface.type==='plane'&&Math.abs(dot(g.surface.n,S.a))<=E&&
   Math.abs(Math.abs(dot(sub(S.p,g.surface.p),g.surface.n))-R)<=T).map(g=>g.surface);
  const P=tangent.filter((g,k)=>!tangent.slice(0,k).some(p=>planes(p,g)));
  add('distinctTangentPlanes:'+P.length);
  if(P.length!==2){failures.push([f.id,fam,P.length]);continue;}
  const V=[...edgeIds].flatMap(i=>(post.M.edges.get(i).v??[]).map(j=>post.M.vertices.get(j).p));
  const v=V.map(a=>dot(a,S.a));const lo=Math.min(...v),hi=Math.max(...v);
  const hits=[];let shifted=0,withoutSpan=0;
  for(const [id,faces] of jj){
   if(faces.size!==2)continue;
   const Q=[...faces].map(g=>g.surface);
   if(!Q.every(g=>g.type==='plane'))continue;
   const e=pre.M.edges.get(id),C=basis(e);
   if(C?.type!=='line'||!e.v||e.v.length!==2||Math.abs(Math.abs(dot(S.a,C.d))-1)>E)continue;
   if((planes(P[0],Q[0],1e-6)&&planes(P[1],Q[1]))||(planes(P[0],Q[1],1e-6)&&planes(P[1],Q[0])))shifted++;
   if(!((planes(P[0],Q[0])&&planes(P[1],Q[1]))||(planes(P[0],Q[1])&&planes(P[1],Q[0]))))continue;
   withoutSpan++;
   const w=e.v.map(j=>dot(pre.M.vertices.get(j).p,S.a));
   const x=Math.min(...w),y=Math.max(...w), overlap=Math.min(hi,y)-Math.max(lo,x);
   if(overlap>T)hits.push([id,pre.mod.get([...faces][0].body),overlap,hi-lo,y-x]);
  }
  add('shiftedPlaneMatches',shifted);
  add('planeMatchesIgnoringSpan',withoutSpan);
  add('matches'+hits.length);
  rows.push([f.id,hits]);
 }
 result.uniqueInputEdges=new Set(rows.filter(q=>q[1].length===1).map(q=>q[1][0][0])).size;
 return {counts:result,rows,failures};
}
