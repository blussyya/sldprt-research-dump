'use strict';

// EXP-843. Check the earlier wrap's logical edge names through a split wall.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_older_wrap_keys.py'),root,maps,'-']));
const K={[Q.file.slice(0,8)]:[Q.stream,Q.owner]};
const order=Q.edges.map(q=>q.key);
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const G=require(p.join(reader,'src/geom/eval'));
const {edgePath}=require(p.join(reader,'src/brep/volume'));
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
  const [stream,feature]=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes);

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
   const namesForReport=Object.fromEntries([...new Set(newFaces.map(v=>v.surface.type))].map(t=>[t,newFaces.filter(v=>v.surface.type===t).length]));
   const T0='EDGE_PERM_ID_2001',T1='FACE_ID_2001';
   function annotations(X){
    const N=new Map(X.nodes.map(q=>[q.index,q])), out={faces:[],edges:[]};
    for(const q of X.nodes){
     if(q.type!==81)continue;
     const t=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
     if(t!==T0&&t!==T1)continue;
     const n=N.get(q.values.owner);
     if(n.type===16&&n.values.owner!==X.body)continue;
     if(n.type===14&&(N.get(n.values.shell)?.values.body??N.get(n.values.front_shell)?.values.body)!==X.body)continue;
     const v=N.get(q.values.fields[2])?.values?.values;
     if(v?.length!==5||v[1]!==Q.owner||v[2]!==Q.stamp)continue;
     if(t===T0){
      const id=n.values.node_id,e=X.M.edges.get(id);
      if(!e)throw Error('missing matched edge');
      out.edges.push({id,fields:v,curve:curve(e).type,adjacent:X.edges.get(id)?.map(x=>[x.id,x.surface.type])});
     }else{
      const id=n.values.node_id,f=X.faces.find(x=>x.id===id);
      if(!f)throw Error('missing matched face');
      out.faces.push({id,fields:v,surface:f.surface.type});
     }
    }
    return out;
   }
   const caps=newFaces.filter(f=>f.surface.type==='offset');
   const desc=caps.map(f=>({id:f.id,offset:f.surface.d,sense:f.surface.basis.sense,basis:f.surface.basis.type,
       previousBasis:B.faces.filter(g=>surface(g)===surface({surface:f.surface.basis})).map(q=>q.id),
       loops:f.loops.map(l=>l.coedges.map(c=>[c.edge, A.edges.get(c.edge).map(q=>[q.id,q.surface.type])]))}));
   const anno=annotations(A), geom=[];
   const cap=caps[0].surface;
   function nearest(P,q){
    const N=64,at=i=>P.t0+(P.t1-P.t0)*i;
    const D=t=>G.dist(G.curvePoint(P.c,at(t)),q);
    let U={j:0,err:D(0)};
    for(let j=1;j<=N;j++){const e=D(j/N);if(e<U.err)U={j,err:e};}
    let l=Math.max(0,U.j-1)/N,h=Math.min(N,U.j+1)/N;
    for(let k=0;k<60;k++){
     const a=l+(h-l)/3,b=h-(h-l)/3;
     if(D(a)<D(b))h=b;else l=a;
    }
    return Math.min(U.err,D((l+h)/2));
   }
   for(const f of anno.faces.filter(v=>v.fields[4]>0)){
    const K=A.faces.find(q=>q.id===f.id);
    const E=anno.edges.filter(q=>q.fields[4]===f.fields[4]&&q.adjacent.some(v=>v[0]===f.id));
    const a=E.find(q=>q.adjacent.some(k=>k[1]==='swept')),b=E.find(q=>q.adjacent.some(k=>k[1]==='offset'));
    if(!a||!b)throw Error('missing root or cap trim');
    const L=edgePath(A.M.edges.get(a.id),A.M.vertices),H=edgePath(A.M.edges.get(b.id),A.M.vertices);
    const Berr=[],Herr=[],F=[],wrong=[],priorFit=[];
    const prior=B.faces.find(g=>g.id===a.adjacent.find(z=>z[1]==='swept')?.[0]);
    if(!prior)throw Error('missing earlier swept support');
    for(let j=0;j<33;j++){
     const pt=j/32;
     const tl=L.t0+(L.t1-L.t0)*pt,th=H.t0+(H.t1-H.t0)*pt;
     const p=G.curvePoint(L.c,tl),q=G.curvePoint(H.c,th);
     if(L.c.type!=='spcurve'||H.c.type!=='spcurve')throw Error('non-parametric edge');
     const [u,v]=G.curvePoint(L.c.c2,tl),{u:x,v:y}=G.surfaceInverse(cap.basis,q,{u,v});
     const r=G.surfaceEval(cap.basis,u,v),c=G.surfaceEval(cap.basis,x,y);
     const yn=G.unit(G.cross(r.du,r.dv)),xn=G.unit(G.cross(c.du,c.dv));
     const d=(cap.basis.sense===-1?-1:1)*cap.d;
     Berr.push(G.dist(p,r.p));
     priorFit.push(G.dist(p,G.surfaceEval(prior.surface,u,v).p));
     wrong.push(nearest(H,G.sub(r.p,G.mul(yn,d))));
     Herr.push(G.dist(q,G.add(c.p,G.mul(xn,d))));
     F.push([nearest(H,G.add(r.p,G.mul(yn,d))),nearest(L,c.p)]);
    }
    geom.push({id:f.id,key:f.fields[4],root:a.id,cap:b.id,rootSurface:L.c.surface.type,capSurface:H.c.surface.type,
               basisFit:Math.max(...Berr),capFit:Math.max(...Herr),earlierSupportFit:Math.max(...priorFit),
               wrongSignMin:Math.min(...wrong),
               nearest:[Math.max(...F.map(q=>q[0])),Math.max(...F.map(q=>q[1]))]});
   }
   const priorAnno=annotations(B);
   if(a.id!==7584||a.to!==7514||a.atom!==152||X.a.get(a.body)!==152||owner!==889||
      priorAnno.edges.length||priorAnno.faces.length||caps.length!==1||caps[0].loops.length!==1||
      caps[0].loops[0].coedges.length!==10||cap.d!==-Q.depth||cap.basis.type!=='swept'||
      geom.length!==5||anno.faces.filter(q=>q.fields[0]===74&&q.fields[4]===0).length!==3)
    throw Error('wrong older wrap state or cap');
   const groups=order.map(k=>{
    const faces=anno.faces.filter(v=>v.fields[0]===74&&v.fields[4]===k);
    const edges=anno.edges.filter(v=>v.fields[0]===31&&v.fields[4]===k);
    const matches=geom.filter(v=>v.key===k);
    if(faces.length!==matches.length||edges.length!==2*matches.length||
       matches.length!==(k===7?2:1)||matches.some(v=>v.wrongSignMin<1e-4||v.earlierSupportFit>T))
     throw Error('wrong split key group '+k);
    return {key:k,walls:matches.map(v=>v.id),trims:matches.map(v=>[v.root,v.cap])};
   });
   const byCap=new Map(geom.map(v=>[v.cap,v.key]));
   const capOrder=caps[0].loops[0].coedges.map(v=>byCap.get(v.edge)??null);
   const names=capOrder.filter(v=>v!==null);
   const dedup=names.filter((v,j)=>v!==names[(j+names.length-1)%names.length]);
   const sameCycle=(v,w)=>v.length===w.length&&v.some((_,i)=>v.every((x,j)=>v[(i+j)%v.length]===w[j]));
   const forward=sameCycle(dedup,order),reverse=sameCycle([...dedup].reverse(),order);
   if(forward||!reverse)throw Error('cap name cycle changed');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,newFaces:namesForReport,caps:desc,
             groups,capOrder,dedup,forward,reverse,geom});
  }
  if(out.length!==1)throw Error('missing owning state');
  rows.push({file:k,feature,stream,depth:Q.depth,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==1)throw Error('missing fixture');
console.log(JSON.stringify(rows));
