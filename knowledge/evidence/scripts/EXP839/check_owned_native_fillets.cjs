'use strict';

// EXP-839. Check selected fillet radii in the exact owning and predecessor bodies.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const checked=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_owned_fillet_radii.py'),root,maps,'original','-']));
const K=Object.fromEntries(checked.cases.map(q=>[q.file,q]));
const expected={
 '07ff8da1':{now:'final:0',prior:858,cy:8,direct:8,sphere:0,torus:2,blend:0},
 '44afdb7c':{now:'final:0',prior:539,cy:12,direct:12,sphere:8,torus:0,blend:0},
 '41b71219':{now:3196,prior:2701,cy:20,direct:12,sphere:0,torus:0,blend:0},
 '678a73af':{now:'final:0',prior:11694,cy:64,direct:64,sphere:0,torus:0,blend:32},
};
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const scale=(a,t)=>a.map(v=>v*t);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const around=(a,b,t)=>Math.abs(a-b)<=t;
const axis=(a,b)=>around(Math.abs(dot(a,b)),1,A);
const edgeIds=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const planeDistance=(S,Q)=>Math.abs(dot(sub(Q,S.p),S.n));
const samePlane=(S,Q)=>axis(S.n,Q.n)&&planeDistance(S,Q.p)<=T;
const curve=e=>{let C=e.curve;while(C?.type==='trimmed')C=C.basis;return C;};
const surface=f=>JSON.stringify(f.surface);

function attrs(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),f=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const key=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(key!=='ATOM_ID_2001'&&key!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const value=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?a:f).set(q.values.owner,value[0]);
 }
 return [a,f];
}

function snapshot(V,g){
 if(topology(V).errors.length)throw Error('native topology at '+g.id);
 const M=build(V),[a,f]=attrs(V);
 return {M,a,f,to:g.to,nodes:V.nodes};
}

function scoped(s,feature,id){
 const ids=[...s.a].filter(([k,v])=>v===id&&s.f.get(k)===feature);
 if(ids.length!==1)throw Error('wrong native owner '+feature);
 const [b]=ids[0],faces=s.M.faces.filter(v=>v.body===b);
 const edges=new Map();
 for(const f of faces)for(const j of edgeIds(f)){
  if(!edges.has(j))edges.set(j,[]);
  edges.get(j).push(f);
 }
 return {...s,faces,edges,body:b};
}

function filletCylinder(after,before,f,r,second=null){
 const S=f.surface,W=edgeIds(f);
 if(S.type!=='cylinder'||!around(S.r,r,T))return null;
 const E=second?[...W,...edgeIds(second)]:[...W];
 const G=[...new Set(E.flatMap(i=>after.edges.get(i)))].filter(q=>q.id!==f.id).map(q=>q.surface);
 const H=G.filter(q=>q.type==='plane'&&Math.abs(dot(q.n,S.a))<=A&&around(planeDistance(q,S.p),r,T));
 const P=H.filter((q,j)=>!H.slice(0,j).some(v=>samePlane(q,v)));
 if(P.length!==2)return null;
 const X=[...W].flatMap(i=>(after.M.edges.get(i).v??[]).map(j=>after.M.vertices.get(j).p)).map(v=>dot(v,S.a));
 const hits=[];
 for(const [id,faces] of before.edges){
  if(faces.length!==2||faces.some(q=>q.surface.type!=='plane'))continue;
  const Q=faces.map(q=>q.surface),e=before.M.edges.get(id),L=curve(e);
  if(L?.type!=='line'||!e.v?.every(j=>j&&before.M.vertices.has(j))||!axis(L.d,S.a))continue;
  if(![Q,[...Q].reverse()].some(w=>w.every((v,j)=>samePlane(P[j],v))))continue;
  const Y=e.v.map(j=>dot(before.M.vertices.get(j).p,S.a));
  const overlap=Math.min(Math.max(...X),Math.max(...Y))-Math.max(Math.min(...X),Math.min(...Y));
  if(overlap>T)hits.push(id);
 }
 return hits.length===1?{face:f.id,earlier:hits[0],maxMetres:Math.max(Math.abs(S.r-r),...P.map(q=>Math.abs(planeDistance(q,S.p)-r)))}:null;
}

function filletTorus(after,before,f,r){
 const S=f.surface;
 if(S.type!=='torus'||!around(S.r,r,T))return null;
 const hits=[];
 for(const [id,F] of before.edges){
  if(F.length!==2)continue;
  const C=curve(before.M.edges.get(id)),U=F.find(q=>q.surface.type==='cylinder'),V=F.find(q=>q.surface.type==='plane');
  if(C?.type!=='circle'||!U||!V||!axis(C.n,S.a)||!axis(U.surface.a,S.a)||!axis(V.surface.n,S.a))continue;
  const along=scale(V.surface.n,r);
  const centreError=dist(sub(C.c,along),S.c);
  const R=C.r-r;
  if(centreError>T||!around(R,S.R,T))continue;
  const rings=[...edgeIds(f)].map(k=>curve(after.M.edges.get(k)));
  if(rings.length!==2||rings.some(k=>k.type!=='circle'||!axis(k.n,S.a)))continue;
  const errors=rings.map(k=>Math.min(Math.max(dist(k.c,C.c),Math.abs(k.r-R)),
                                     Math.max(dist(k.c,S.c),Math.abs(k.r-C.r))));
  if(Math.max(...errors)>T)continue;
  hits.push({face:f.id,earlier:id,maxMetres:Math.max(...errors,centreError,Math.abs(R-S.R),Math.abs(r-S.r))});
 }
 return hits.length===1?hits[0]:null;
}

function bridge(A0,B0,f,second,r){
 const S=f.surface,E=new Set([...edgeIds(f),...edgeIds(second)]);
 const sides=[...new Set([...E].flatMap(j=>A0.edges.get(j)))].filter(q=>q.surface.type==='plane'&&
   Math.abs(dot(q.surface.n,S.a))<=1e-10&&around(planeDistance(q.surface,S.p),r,T));
 if(sides.length!==2||!axis(sides[0].surface.n,sides[1].surface.n)||
     !around(planeDistance(sides[0].surface,sides[1].surface.p),2*r,T))return null;
 const current=[...E].flatMap(j=>(A0.M.edges.get(j).v??[]).filter(Boolean).map(k=>dot(A0.M.vertices.get(k).p,S.a)));
 const output=[];
 for(const v of B0.faces){
  const P=v.surface;
  if(P.type!=='plane'||Math.abs(dot(P.n,S.a))>1e-10||
      axis(P.n,sides[0].surface.n))continue;
  const sup=sides.map(q=>[...edgeIds(v)].filter(id=>{
    const G=B0.edges.get(id),e=B0.M.edges.get(id),C=curve(e);
    if(C?.type!=='line'||!axis(C.d,S.a)||!e.v?.every(j=>j&&B0.M.vertices.has(j))||G.length!==2||
       !G.some(z=>z.id!==v.id&&z.surface.type==='plane'&&samePlane(z.surface,q.surface)))return false;
    const Y=e.v.map(j=>dot(B0.M.vertices.get(j).p,S.a));
    return Math.min(Math.max(...current),Math.max(...Y))-Math.max(Math.min(...current),Math.min(...Y))>T;
  }));
  if(sup.every(a=>a.length===1))output.push({removedPlane:v.id,oldEdges:sup.map(v=>v[0]),radiusDistance:planeDistance(P,S.p)});
 }
 const hits=output.filter(q=>around(q.radiusDistance,r,T));
 if(hits.length!==1||output.length!==2||A0.faces.some(q=>q.id===hits[0].removedPlane))return null;
 const k=sides.findIndex(q=>[...edgeIds(f)].some(j=>A0.edges.get(j).includes(q)));
 if(k<0)return null;
 return {walls:sides.map(q=>q.id),bridge:hits[0].removedPlane,earlier:hits[0].oldEdges[k],
         maxMetres:Math.abs(hits[0].radiusDistance-r),competingPlane:output.find(q=>q!==hits[0]).removedPlane,
         competingDistance:output.find(q=>q!==hits[0]).radiusDistance};
}
const rows=[],seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex'),k=h.slice(0,8);
  if(!K[k]||seen.has(k))continue;
  seen.add(k);
  const {stream,owner:feature,radiusAt:at,radius:r,atom}=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes),root=Buffer.from(S[n]);
  if(root.readDoubleLE(at)!==r)throw Error('radius drift');
  const centres=[31,55].map(off=>Array.from({length:3},(_,j)=>root.readDoubleLE(at+off+8*j)));
  const part=P.sections(S[n.replace(/-ResolvedFeatures$/,'-Partition')],0),keep=[],priors=new Map(),out=[];
  function now(V,g) {
   const [at,f]=attrs(V);
   const body=[...f].filter(([,j])=>j===feature);
   const incoming=priors.get(g.id);
   if(!body.length&&!incoming)return;
   const X=snapshot(V,g);
   for(const [b] of body){
    if(at.get(b)!==atom)throw Error('wrong selected native atom');
    const s=scoped(X,feature,atom);
    keep.push({scope:s,id:g.id,body:b,atom:at.get(b),to:g.to,feature});
    if(g.to)priors.set(g.to,X);
   }
   if(incoming)priors.set(g.id,X);
  }
  for(const [j,sec] of part.out.entries()){
   if(sec.kind!=='partition')continue;
   const b=Buffer.from(sec.body),parsed=XT.parse(b,true);
   if(parsed.error)throw Error(parsed.error);
   const next=part.out[j+1],id='final:'+j;
   now(parsed,{id,to:null});
   if(next?.kind!=='deltas')continue;
   const res=delta(Buffer.from(next.body),{bytes:b,parsed},XT,(g,live)=>{
    const V={...parsed,nodes:[...live.values()]};
    if(g.prev===0&&g.header[4]===0&&keep.some(t=>t.id===id)){
      for(const t of keep.filter(t=>t.id===id))t.to=g.id;
      priors.set(g.id,1);
    }
    now(V,g);
   });
   if(res.error||Object.keys(res.mismatch??{}).length)throw Error(JSON.stringify(res.error??res.mismatch));
  }
  for(const a of keep){
   const X=priors.get(a.to),A=a.scope;
   if(!X||!X.a.has(a.body)){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingPrevious:true});continue;}
   const owner=X.f.get(a.body);
   if(!owner){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingOwner:true});continue;}
   const B=scoped(X,owner,X.a.get(a.body));
   const old=new Set(B.faces.map(surface)),newFaces=A.faces.filter(v=>!old.has(surface(v)));
   const names=Object.fromEntries([...new Set(newFaces.map(v=>v.surface.type))].map(t=>[t,newFaces.filter(v=>v.surface.type===t).length]));
   const outFaces=[];
   let wrongRadius=0;
   for(const q of newFaces){
    const v=q.surface;
    const same=([...new Set([...edgeIds(q)].flatMap(i=>A.edges.get(i)))].filter(f=>f.id!==q.id&&
           f.surface.type==='cylinder'&&v.type==='cylinder'&&axis(f.surface.a,v.a)&&
           around(f.surface.r,v.r,T)&&normAxis(sub(f.surface.p,v.p),v.a)<=T));
    const positive=filletCylinder(A,B,q,r)??(same.length===1?filletCylinder(A,B,q,r,same[0]):null)??filletTorus(A,B,q,r);
    const atRadius=['cylinder','torus','sphere'].includes(v.type)&&around(v.r,r,T);
    if(['cylinder','torus','sphere'].includes(v.type)&&around(v.r,r+1e-6,T))wrongRadius++;
    if(atRadius){
     const adj=[...new Set([...edgeIds(q)].flatMap(i=>A.edges.get(i)))].filter(v=>v.id!==q.id);
     outFaces.push({id:q.id,type:v.type,positive,coaxial:same.map(x=>x.id),
                   bridge:same.length===1?bridge(A,B,q,same[0],r):null,adjacent:adj.map(v=>[v.id,v.surface.type]),
                   centreResiduals:centres.map(p=>v.type==='cylinder'?normAxis(sub(p,v.p),v.a):dist(p,v.c??v.p))});
    }
   }
   const rounded=new Map(outFaces.flatMap(x=>x.positive?[[x.id,x.positive]]:[]));
   const supports=[];
   for(const q of newFaces.filter(q=>['sphere','blend','torus'].includes(q.surface.type))){
    const S=q.surface,G=[...new Set([...edgeIds(q)].flatMap(i=>A.edges.get(i)))].filter(x=>x.id!==q.id);
    const C=G.filter(q=>rounded.has(q.id));
    let corner=null;
    if(S.type==='sphere'&&C.length===3){
     const edges=C.map(x=>B.M.edges.get(rounded.get(x.id).earlier));
     const I=edges[0].v.filter(j=>edges.every(e=>e.v.includes(j)));
     if(I.length===1){
      const V=B.M.vertices.get(I[0]).p;
      const planes=[...new Set(edges.flatMap(x=>B.edges.get(x.id)))].filter(x=>x.surface.type==='plane');
      const radii=planes.map(x=>Math.abs(planeDistance(x.surface,S.c)-r));
      const axes=C.map(x=>normAxis(sub(S.c,x.surface.p),x.surface.a));
      const edgesA=[...edgeIds(q)].map(j=>curve(A.M.edges.get(j)));
      corner={vertex:I[0],planes:planes.length,maxMetres:Math.max(...radii,...axes,
              Math.abs(dist(V,S.c)-Math.sqrt(3)*r)),trimCircles:edgesA.filter(v=>v?.type==='circle').length};
     }
    }
    supports.push({id:q.id,type:S.type,radius:S.r??null,knownCylinders:C.map(x=>x.id),corner});
   }
   const controls=[A,B].map(S=>{
    const refs=new Set(K[k].items.flatMap(q=>q[2]===null?[]:[q[2]]));
    const aliases=[];
    for(const id of S.edges.keys()){
     const q=S.nodes.find(x=>x.index===id);
     if([id,q?.values.node_id,q?.values.section_node_id].some(k=>refs.has(k)))aliases.push(id);
    }
    return aliases;
   });
   const V=expected[k],cylinders=outFaces.filter(q=>q.type==='cylinder'),direct=cylinders.filter(q=>q.positive);
   const Pairs=cylinders.filter(q=>!q.positive);
   const sharp=cylinders.flatMap(q=>q.positive?[q.positive.earlier]:q.bridge?[q.bridge.earlier]:[]);
   if(a.id!==V.now||a.to!==V.prior||wrongRadius||cylinders.length!==V.cy||direct.length!==V.direct||
      sharp.length!==V.cy||new Set(sharp).size!==sharp.length||controls[1].some(q=>sharp.includes(q))||
      Pairs.some(q=>q.coaxial.length!==1||!q.bridge)||new Set(Pairs.map(q=>q.coaxial[0])).size!==Pairs.length)
    throw Error('wrong radius, owner, or direct sharp edges for '+k);
   const count=Object.fromEntries(['sphere','torus','blend'].map(t=>[t,supports.filter(q=>q.type===t).length]));
   if(Object.keys(count).some(t=>count[t]!==V[t])||
      supports.some(t=>t.type==='sphere'&&(!t.corner||t.corner.planes!==3||
       t.corner.maxMetres>T||t.corner.trimCircles!==3))||
      supports.some(t=>t.type!=='sphere'&&t.knownCylinders.length!==2))
    throw Error('wrong additional surfaces for '+k);
   const attached=supports.flatMap(q=>q.knownCylinders);
   if(k==='678a73af'&&new Set(attached).size!==64)throw Error('blend pairs do not partition the cylinders');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,newFaces:names,archivedEdgeCount:K[k].items.length,
             wrongRadius,edgeReferenceAliases:controls,atRadius:outFaces,supports});
  }
  if(out.length!==1||!out[0].atRadius)throw Error('missing native state pair for '+k);
  rows.push({file:k,feature,stream,measuredRadius:r,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==4)throw Error('missing fixture');
console.log(JSON.stringify(rows));
