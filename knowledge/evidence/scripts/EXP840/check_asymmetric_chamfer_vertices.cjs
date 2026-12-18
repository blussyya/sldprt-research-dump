'use strict';

// EXP-840. Rebuild each chamfer's four trim vertices from its earlier FIN pair.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_asymmetric_chamfer.py'),root,maps,'-']));
const K={[Q.file.slice(0,8)]:[Q.stream,Q.feature,Q.distanceAt,Q.distance]};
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

const rows=[],seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex'),k=h.slice(0,8);
  if(!K[k]||seen.has(k))continue;
  seen.add(k);
  const [stream,feature,at,r]=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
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
    const s=scoped(X,feature,at.get(b));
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
   const desc=[];
   const add=(a,b)=>a.map((x,j)=>x+b[j]);
   const d=Q.distance,t=Q.angle,near=(a,b,bar=T)=>Math.abs(a-b)<=bar;
   const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
   const allv=f=>[...new Set([...edgeIds(f)].flatMap(i=>(A.M.edges.get(i).v??[]).filter(Boolean)))];
   for(const f of newFaces){
    const S=f.surface,W=edgeIds(f), ids=allv(f), V=ids.map(j=>A.M.vertices.get(j).p);
    const beforeEdges=[],G=[...new Set([...W].flatMap(j=>A.edges.get(j)))].filter(x=>x.id!==f.id);
    const candidate=(target)=>G.filter(v=>v.surface.type==='plane'&&near(Math.abs(dot(v.surface.n,S.n)),target,1e-10));
    const C0=candidate(Math.sin(t)),C1=candidate(Math.cos(t));
    if(C0.length!==1||C1.length!==1||G.length!==4||V.length!==4)throw Error('chamfer topology');
    const [a,b]=[C0[0].surface,C1[0].surface];
    for(const [id,faces] of B.edges){
     const e=B.M.edges.get(id);
     if(faces.length!==2||faces.some(p=>p.surface.type!=='plane')||
       ![faces,[...faces].reverse()].some(P=>samePlane(P[0].surface,a)&&samePlane(P[1].surface,b))||
       curve(e)?.type!=='line'||e.v?.length!==2||e.v.some(x=>!x))continue;
     const P=e.v.map(i=>B.M.vertices.get(i).p),axis=curve(e).d;
     const U=P.map(x=>dot(x,axis)).sort((l,r)=>l-r),Y=V.map(x=>dot(x,axis));
     if(!near(U[0],Math.min(...Y))||!near(U[1],Math.max(...Y)))continue;
     beforeEdges.push([id,faces]);
    }
    if(beforeEdges.length!==1)throw Error('earlier edge '+f.id+' '+beforeEdges.length);
    const [[id,faces]]=beforeEdges,e=B.M.edges.get(id);
    const fins=faces.map(v=>[v,[...v.loops.flatMap(L=>L.coedges)].find(q=>q.edge===id)]);
    const negative=fins.find(q=>q[1]?.sense===false)?.[0],positive=fins.find(q=>q[1]?.sense===true)?.[0];
    if(!negative||!positive||!samePlane(negative.surface,a)||!samePlane(positive.surface,b)||
       Math.abs(dot(negative.surface.n,positive.surface.n))>1e-10)
     throw Error('wrong FIN ordering');
    const P=e.v.map(k=>B.M.vertices.get(k).p);
    const construct=(angle,side,flip,ignoreSense=false)=>{
     const [N,Y]=side?[positive.surface.n,negative.surface.n]:[negative.surface.n,positive.surface.n];
     const sign=flip?-1:1,sense=ignoreSense||positive.sameSense?1:-1;
     return P.flatMap(p=>[add(p,scale(Y,-sign*d*Math.tan(angle))),add(p,scale(N,sign*sense*d))]);
    };
    const any=(q)=>V.filter(v=>dist(v,q)<=T);
    const predicted=construct(t,false,false);
    const by=predicted.map(any);
    const residuals=predicted.map((q,j)=>by[j].length===1?dist(q,by[j][0]):Infinity);
    if(residuals.some(x=>x>T)||new Set(by.flat()).size!==4)throw Error('wrong chamfer trim set');
    const swapped=construct(t,true,false).filter(q=>any(q).length).length;
    const reversed=construct(t,false,true).filter(q=>any(q).length).length;
    const shifted=construct(t+1e-5,false,false).filter(q=>any(q).length).length;
    const ignoredSense=construct(t,false,false,true).filter(q=>any(q).length).length;
    if(swapped||reversed||shifted!==2||ignoredSense!==(positive.sameSense?4:2))
     throw Error(JSON.stringify({swapped,reversed,shifted,ignoredSense}));
    const normal=cross(sub(predicted[1],predicted[0]),sub(predicted[2],predicted[0]));
    const normalResidual=Math.abs(Math.abs(dot(normal,S.n)/Math.hypot(...normal))-1);
    if(normalResidual>1e-10)throw Error('wrong reconstructed plane normal');
    const f64=predicted.filter((q,i)=>q.every((x,j)=>Object.is(x,by[i][0][j]))).length;
    const f32=predicted.filter((q,i)=>q.every((x,j)=>Object.is(Math.fround(x),Math.fround(by[i][0][j])))).length;
    desc.push({id:f.id,prior:id,negativeFin:negative.id,positiveFin:positive.id,
               maxMetres:Math.max(...residuals),normalResidual,matchedVertices:4,exactF64:f64,exactF32:f32,
               positiveSense:positive.sameSense,swapped,reversed,shifted,ignoredSense});
   }
   if(new Set(desc.map(q=>q.prior)).size!==20||desc.length!==Q.rows.length||
      a.id!==3221||a.to!==3213||a.atom!==Q.atom||owner!==Q.priorFeature)
    throw Error('native owner or earlier edge count changed');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,newFaces:names,surfaces:desc});
  }
  rows.push({file:k,feature,stream,measuredRadius:r,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==1||rows.length!==1||rows[0].states.length!==1)throw Error('missing native body');
console.log(JSON.stringify(rows));
