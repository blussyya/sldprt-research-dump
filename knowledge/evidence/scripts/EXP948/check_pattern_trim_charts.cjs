'use strict';

// EXP-948. Check the saved ellipses and two-cylinder chart fields against the preceding stock.
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const path=JSON.parse(fs.readFileSync(0,'utf8'));

const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),
 {edgePath}=require(p.join(reader,'src/brep/volume'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;

function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),bodies=new Map();
 for(const n of N.values()){
  if(n.type!==81||N.get(n.values.owner)?.name!=='BODY')continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!bodies.has(n.values.owner))bodies.set(n.values.owner,{});
  bodies.get(n.values.owner)[key]=v[0];
 }
 return bodies;
}

function scope(S,b){
 const F=S.faces.filter(f=>f.body===b),refs=new Map();
 for(const f of F)for(const q of f.loops)for(const c of q.coedges){
  if(!refs.has(c.edge))refs.set(c.edge,[]);
  refs.get(c.edge).push(f);
 }
 const E=[...refs.keys()].map(q=>S.edges.get(q)),V=new Map();
 for(const e of E)for(const x of e.v??[]){
  if(x)V.set(x,S.vertices.get(x).p);
 }
 return {E,V,refs};
}

const h='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b';
const name='Contents/Config-0-ResolvedFeatures';
const targets=new Set([914]);
let raw;
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const f of fs.readdirSync(path,{recursive:true})){
  if(!f.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,f));
  if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
const streams=P.streams(raw);
const b=streams[name],sections=P.sections(streams[name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
const classAt=b.indexOf(Buffer.from('moCurvePattern_c'));
assert.equal(classAt,896238);
const mark=n=>Buffer.concat([Buffer.from([255,254,255,n.length]),Buffer.from(n,'utf16le')]);
const offsets=new Map();
for(const text of ['D1','D3','D2','D4']){
 const m=mark(text),a=b.indexOf(m,classAt),v=a+m.length+18;
 assert(a>=classAt&&a<973420&&b[v-8]===255&&b[v-7]===255);
 offsets.set(text,v);
}
const count=b.readUInt32LE(offsets.get('D1')),step=b.readDoubleLE(offsets.get('D3'));
const dir=Array.from({length:3},(_,i)=>b.readDoubleLE(969796+8*i));
assert.equal(count,8);assert.equal(step,.00635);assert.equal(b.readUInt32LE(offsets.get('D2')),1);
assert.equal(b.readDoubleLE(offsets.get('D4')),.05);assert(Math.abs(G.norm(dir)-1)<1e-12);
const W=new Map(),Q=[];
function scan(S,id,to,segment){
 const a=attributes(S),match=[...a].filter(([,q])=>targets.has(q.LAST_BODY_MODIFYING_FEATURE_ID));
 const W0={S,id,to,segment,a};W.set(segment+':'+id,W0);
 for(const [j,v]of match)Q.push({body:j,owner:v.LAST_BODY_MODIFYING_FEATURE_ID,atom:v.ATOM_ID_2001,state:W0});
}
for(const [i,s]of sections.entries()){
 if(s.kind!=='partition')continue;
 const b=Buffer.from(s.body),base=XT.parse(b,true);
 assert(!base.error);
 scan(base,'final',null,i);
 if(sections[i+1]?.kind!=='deltas')continue;
 const d=delta(Buffer.from(sections[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
  if(!g.prev&&g.header[4]===0)W.get(i+':final').to=g.id;
  scan({...base,nodes:[...live.values()]},g.id,g.to,i);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
function geom(M,body,W){
 const N=new Map(W.S.nodes.map(n=>[n.index,n])),tagged=new Map();
 for(const q of N.values()){
  if(q.type!==81||N.get(N.get(q.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const owner=N.get(q.values.owner);if(owner?.type!==14)continue;
  const ix=owner.values.section_node_id??owner.values.node_id;
  const v=q.values.fields.flatMap(x=>N.get(x)?.type===82?Array.from(N.get(x).values.values):[]);
  if(!tagged.has(ix))tagged.set(ix,[]);
  tagged.get(ix).push(v);
 }
 const K=scope(M,body),V=[...K.V],F=M.faces.filter(x=>x.body===body);
 return {V,F:F.map(f=>({id:f.id,displayId:f.displayId,surface:f.surface,claims:tagged.get(f.displayId)??[],
                        loops:f.loops.map(l=>l.coedges.map(c=>[c.edge,M.edges.get(c.edge)?.v]))})),
         E:K.E.map(e=>{
          let a=null;
          if(e.v?.every(v=>M.vertices.has(v))&&e.curve.type==='circle'){
            const {c,t0,t1}=edgePath(e,M.vertices);
            a={span:Math.abs(t1-t0),mid:G.curvePoint(c,(t0+t1)/2)};
          }
          return [e.id,e.v,e.curve,a];
         }),owner:W.a.get(body)};
}
const rows=[];
for(const x of Q){
 const s=x.state,t=W.get(s.segment+':'+s.to),M=build(s.S);
 const own=geom(M,x.body,s);
 let before=[];
 if(t){
  const P=build(t.S);
  before=[...t.a].filter(([b,v])=>v.ATOM_ID_2001).map(([b])=>geom(P,b,t));
 }
 rows.push({owner:x.owner,atom:x.atom,body:x.body,state:s.id,prior:s.to,now:own,before});
}
const [r0]=rows;
assert.equal(rows.length,1);assert.equal(r0.state,10773);assert.equal(r0.prior,10780);
const old=r0.before.find(q=>q.owner.ATOM_ID_2001===129),nr=r0.now;
assert.equal(r0.atom,130);
const ov=new Map(old.V),nv=new Map(nr.V),of=new Map(old.F.map(f=>[f.id,f]));
const addedF=nr.F.filter(f=>!of.has(f.id));
assert.equal(path.file,h);assert.equal(path.sketch,909);assert.equal(path.planeID,876);
assert.equal(addedF.length,32);assert(G.dist(path.direction,dir)<1e-12);
const {length:L,radius:R,normal,centre,join,start}=path;
assert.equal(step,path.step);
function rotate(q,t){
 return G.add(G.add(G.mul(q,Math.cos(t)),G.mul(G.cross(normal,q),Math.sin(t))),
    G.mul(normal,G.dot(normal,q)*(1-Math.cos(t))));
}
const points=(f,V)=>[...new Set(f.loops.flatMap(l=>l.flatMap(([,v])=>v??[])).filter(Boolean))]
 .map(v=>V.get(v));
function error(A,B){
 const distance=(X,Y)=>Math.max(...X.map(x=>Math.min(...Y.map(y=>G.dist(x,y)))));
 assert(A.length&&B.length);
 return Math.max(distance(A,B),distance(B,A));
}
const seedR=old.F.filter(f=>f.surface.type==='cylinder'&&f.claims.some(q=>q[0]===83&&q[1]===874&&[16,18].includes(q[4])))
 .map(q=>q.surface.r);
assert.equal(seedR.length,2);assert(Math.abs(seedR[0]-seedR[1])<1e-12);
const r=seedR[0];
function at(n,curveRadius=R,sign=1){
 const delta=n*step;
 if(delta<=L)return {base:G.add(start,G.mul(dir,delta)),angle:0};
 const angle=sign*(delta-L)/curveRadius;
 return {base:G.add(centre,rotate(G.sub(join,centre),angle)),angle};
}
function apply(p,q,mode=1){
 const d=rotate(dir,q.angle),z=G.add(q.base,rotate(G.sub(p,start),q.angle));
 if(mode===2)return G.add(z,G.mul(G.sub(d,dir),r));
 return G.add(z,G.mul(d,mode*r*(1-Math.cos(q.angle))));
}
const owners=new Map([[3,3340],[17,3332],[16,3336],[18,3328]]);
const ids=f=>f.loops.flatMap(a=>a.flatMap(([,v])=>v??[])).filter(Boolean);
const afterNew=[...nv].filter(([id,x])=>[...ov.values()].every(q=>G.dist(x,q)>T));
const oldEdges=old.E.filter(x=>x[2].type==='line'&&x[1]?.every(q=>ov.has(q))).map(([id,V])=>{
 return {id,v:V.map(i=>ov.get(i)),owners:old.F.filter(f=>f.loops.some(L=>L.some(([j])=>j===id))).map(g=>[g.id,g.surface.type])};
});
const edgeMap=new Map(old.E.map(e=>[e[0],e]));
function cylinderRoots(S,Q,D){
 const off=G.sub(Q,S.p),V=G.sub(D,G.mul(S.a,G.dot(S.a,D)));
 const U=G.sub(off,G.mul(S.a,G.dot(S.a,off))),A=G.dot(V,V),B=G.dot(U,V),C=G.dot(U,U)-S.r*S.r;
 const d=B*B-A*C;
 if(A<1e-24||d<-1e-25)return [];
 const y=Math.sqrt(Math.max(0,d));
 return [(-B+y)/A,(-B-y)/A];
}
function intersection(S,Q,D){
 if(S.type==='cylinder')return cylinderRoots(S,Q,D);
 if(S.type==='plane'){
  const dd=G.dot(D,S.n);
  return Math.abs(dd)<1e-12?[]:[G.dot(G.sub(S.p,Q),S.n)/dd];
 }
 return [];
}
function merge(Q,z){
 const same=Q.find(r=>G.dist(r.p,z.p)<=T);
 if(same){for(const f of z.faces)same.faces.add(f);}
 else Q.push(z);
}
function copy(n,mode){
 const q=at(n);
 const src=new Map([...owners].map(([r,f])=>[r,of.get(f)]));
 const learned=new Map([[16,new Set()],[18,new Set()]]);
 const cylinders=new Map();
 const gen=[],seams=[];
 for(const k of [16,18]){
  const S=src.get(k),s=S.surface,p=apply(s.p,q,mode),a=rotate(s.a,q.angle);
  cylinders.set(k,{p,a,r:s.r});
  for(const j of [3,17]){
   const P=src.get(j),f=P.surface,N=rotate(f.n,q.angle);
   const signed=G.dot(G.sub(apply(f.p,q,mode),p),N);
   assert(Math.abs(Math.abs(signed)-s.r)<=T);
   const centre=G.add(p,G.mul(N,signed)),rays=[];
   for(const F of old.F){
    for(const x of intersection(F.surface,centre,a)){
     merge(rays,{p:G.add(centre,G.mul(a,x)),faces:new Set([F.id])});
    }
   }
   const key=new Set(ids(P)),start=[...new Set(ids(S))].filter(x=>key.has(x));
   assert.equal(start.length,2);
   const hits=start.map(i=>{
    const v=apply(ov.get(i),q,mode),list=rays.map(r=>({r,d:G.dist(v,r.p)})).sort((a,b)=>a.d-b.d);
    const {r,d}=list[0];
    for(const f of r.faces)learned.get(k).add(f);
    return {p:r.p,from:[...r.faces],guessError:d};
   });
   gen.push({roles:[j,k],hits});
  }
 }
 for(const k of [16,18]){
  const S=src.get(k),s=cylinders.get(k);
  const arcs=S.loops.flatMap(a=>a.map(([e])=>edgeMap.get(e)[3])).filter(Boolean);
  assert(arcs.length===2&&arcs.every(q=>Math.abs(q.span-Math.PI)<=1e-10));
  const axis=s.a,stock=learned.get(k),mid=G.sub(apply(arcs[0].mid,q,mode),s.p),
    radial=G.sub(mid,G.mul(axis,G.dot(axis,mid)));
  for(const row of oldEdges){
   const ft=row.owners.filter(([id])=>stock.has(id));
   if(!ft.some(x=>x[1]==='plane')||!ft.some(x=>x[1]==='cylinder'))continue;
   const [A,B]=row.v,d=G.sub(B,A);
   if(G.norm(d)<1e-9)continue;
   for(const t of cylinderRoots(s,A,d)){
    if(t<-1e-10||t>1+1e-10)continue;
    const v=G.add(A,G.mul(d,t));
    if(G.dot(G.sub(v,s.p),radial)<=0)continue;
    if(seams.some(x=>G.dist(x.p,v)<=T)||gen.some(g=>g.hits.some(x=>G.dist(x.p,v)<=T)))continue;
    seams.push({role:k,edge:row.id,p:v});
   }
  }
 }
 return {gen,seams,predicted:gen.flatMap(z=>z.hits.map(x=>x.p)).concat(seams.map(x=>x.p))};
}
const out=[],TOL=1e-9;
const nowEdges=new Map(nr.E.map(q=>[q[0],q]));
const oldFaces=new Map(old.F.map(f=>[f.id,f]));
const pointOn=(s,u,v)=>G.add(G.add(s.p,G.mul(s.a,v)),G.mul(G.add(
 G.mul(s.x,Math.cos(u)),G.mul(G.cross(s.a,s.x),Math.sin(u))),s.r));
const radial=(S,p)=>{
 const v=G.sub(p,S.p);
 return G.sub(v,G.mul(S.a,G.dot(S.a,v)));
};
const surfaceError=(S,p)=>Math.abs(G.norm(radial(S,p))-S.r);
const sameCylinder=(A,B)=>A.type==='cylinder'&&B.type==='cylinder'&&Math.abs(A.r-B.r)<=TOL&&
 G.norm(G.cross(A.a,B.a))<=1e-12&&G.norm(G.cross(A.a,G.sub(A.p,B.p)))<=TOL;
const stockBySide=(c,role)=>new Set(c.gen.filter(d=>d.roles.includes(role)).flatMap(z=>z.hits.flatMap(h=>h.from)));
for(let n=5;n<count;n++){
 const moving=at(n),clip=copy(n,1),seen=new Set();
 for(const role of [16,18]){
  const pred=of.get(owners.get(role)).surface;
  const side={...pred,p:apply(pred.p,moving),a:rotate(pred.a,moving.angle)};
  const stock=[...stockBySide(clip,role)].map(i=>oldFaces.get(i));
  const [newF,...rest]=addedF.filter(f=>f.claims.some(w=>w[0]===54&&w[1]===914&&w[4]===n&&w[10]===role));
  assert(newF&&!rest.length);
  const edges=newF.loops.flatMap(L=>L.map(x=>x[0])).map(e=>nowEdges.get(e));
  for(const [id,v,w]of edges){
   if(seen.has(id))continue;
   seen.add(id);
   const c=w.type==='trimmed'?w.basis:w;
   if(c.type==='ellipse'){
    const results=[];
    for(const g of stock.filter(q=>q.surface.type==='plane')){
     const N=g.surface.n,cos=G.dot(N,side.a);
     if(Math.abs(cos)<1e-12)continue;
     const centre=G.add(side.p,G.mul(side.a,G.dot(G.sub(g.surface.p,side.p),N)/cos));
     const normal=G.norm(G.cross(N,c.n));
     const axis=G.unit(G.sub(side.a,G.mul(N,cos))),axisError=G.norm(G.cross(axis,c.x));
     const radius=Math.max(Math.abs(side.r/Math.abs(cos)-c.r1),Math.abs(side.r-c.r2));
     if(G.dist(centre,c.c)<=TOL&&normal<=1e-12&&axisError<=1e-12&&radius<=TOL){
      results.push({face:g.id,centre:G.dist(centre,c.c),normal,axis:axisError,radius,
                   innerRadius:side.r,majorRadius:side.r/Math.abs(cos)});
     }
    }
    assert(results.length);
    out.push({n,role,edge:id,type:'ellipse',trimmed:w.type==='trimmed',results});
   }else if(c.type==='intersection'){
    const matching=c.surfaces.map(s=>sameCylinder(s,side));
    assert.equal(matching.filter(Boolean).length,1);
    const oldIndex=matching[0]?1:0;
    const matches=stock.filter(f=>sameCylinder(f.surface,c.surfaces[oldIndex]));
    assert(matches.length);
    const prior=matches[0].surface;
    const rowStats={storedSurfaceError:0,sourceSurfaceError:0,widths:{},uv:[0,0],maxParameterPositionError:[0,0],
        directionError:0,tangentReversedError:0,tangents:0,missUV:[0,0],lastStoredScalarNonzero:0,
        swappedParameterHits:0,reversedTangentHits:0};
    const hemisphere=G.unit(radial(side,apply(old.E.find(e=>e[2].type==='circle'&&
       of.get(owners.get(role)).loops.some(l=>l.some(([id])=>id===e[0])))[3].mid,moving)));
    let opposite=0;
    for(const z of c.chart){
     const q=z.slice(0,3);
     assert(q.every(Number.isFinite));
     rowStats.widths[z.length]=(rowStats.widths[z.length]??0)+1;
     rowStats.storedSurfaceError=Math.max(rowStats.storedSurfaceError,...c.surfaces.map(S=>surfaceError(S,q)));
     rowStats.sourceSurfaceError=Math.max(rowStats.sourceSurfaceError,surfaceError(prior,q),surfaceError(side,q));
     opposite+=Number(G.dot(hemisphere,radial(side,q))< -TOL);
     if(z.length!==11)continue;
     for(let j=0;j<2;j++){
      if(!Number.isFinite(z[3+j])||!Number.isFinite(z[5+j])){
       assert(!Number.isFinite(z[3+j])&&!Number.isFinite(z[5+j]));
       rowStats.missUV[j]++;
       continue;
      }
      const S=c.surfaces[j],p=pointOn(S,z[3+j],z[5+j]);
      rowStats.uv[j]++;
      rowStats.maxParameterPositionError[j]=Math.max(rowStats.maxParameterPositionError[j],G.dist(p,q));
      rowStats.swappedParameterHits+=G.dist(pointOn(S,z[5+j],z[3+j]),q)<=TOL;
     }
     const N=c.surfaces.map(s=>G.unit(radial(s,q))),t=G.unit(G.cross(N[0],N[1]));
     const v=z.slice(7,10);
     rowStats.tangents++;
     rowStats.directionError=Math.max(rowStats.directionError,G.dist(t,v));
     rowStats.tangentReversedError=Math.max(rowStats.tangentReversedError,G.dist(G.mul(t,-1),v));
     rowStats.reversedTangentHits+=G.dist(G.mul(t,-1),v)<=TOL;
     rowStats.lastStoredScalarNonzero+=z[10]!==0;
    }
    out.push({n,role,edge:id,type:'intersection',stock:matches.map(q=>q.id),oldIndex,opposite,...rowStats});
   }
  }
 }
}
const curves=out.filter(q=>q.type==='intersection'),ellipses=out.filter(q=>q.type==='ellipse');
assert(curves.length===12&&ellipses.length===4);
assert(curves.reduce((n,q)=>n+(q.widths[3]??0),0)===60);
assert(curves.reduce((n,q)=>n+(q.widths[11]??0),0)===99);
assert(curves.every(q=>q.sourceSurfaceError<=TOL&&q.directionError<=1e-12&&
 q.maxParameterPositionError.every(e=>e<=TOL)&&!q.swappedParameterHits&&!q.reversedTangentHits));
console.log(JSON.stringify({file:h,owner:914,out},null,2));
