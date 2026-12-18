'use strict';

// The three controls have only planar and cylindrical support and line or circular trim.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),H=require(p.join(reader,'src/container/history')),
 {build}=require(p.join(reader,'src/brep/native')),D=require(p.join(reader,'src/display')),
 G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const ids=['C04_cube_hole_5mm','C05_cube_hole_3mm','C08_cube_second_hole_modified','C11_cube_hole_4mm'];
const dot=G.dot,dist=G.dist,norm=G.norm,sub=G.sub,cross=G.cross;
const tol=1e-12,saveTol=1e-8;
const max=x=>Math.max(0,...x),flip=x=>x.map(v=>-v);
const axis=(a,b)=>Math.min(dist(a,b),dist(a,flip(b)));
function points(face){
 return Array.from({length:face.vertexCount},(_,i)=>Array.from(face.vertices.slice(3*i,3*i+3)));
}
function read(fn){
 const raw=fs.readFileSync(fn),all=P.streams(raw,codec);
 const info=H.saved(Object.keys(all),k=>all[k]),code=info.version;
 const date=info.history.filter(q=>q.version===code).at(-1)?.date??null;
 const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const selected=P.extractPrimary(raw,native,codec);
 assert(selected.candidates.length===1);
 const N=P.assemble(native,selected.name,codec,{});
 assert(!N.parsed.error);
 const m=build(N.parsed),display=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
 assert(m.faces.length&&m.bodies.length===1&&display.faces.length===m.faces.length);
 return {sha:createHash('sha256').update(raw).digest('hex'),code,date,schema:N.parsed.header.schema,m,display};
}
function edge(e,m){
 const {c,t0,t1}=edgePath(e,m.vertices);
 if(c.type==='line'){
  assert(e.v?.length===2);
  return {kind:c.type,points:e.v.map(k=>m.vertices.get(k).p)};
 }
 assert(c.type==='circle');
 if(!e.v)return {kind:'ring',centre:c.c,r:c.r,normal:c.n};
 return {kind:c.type,centre:c.c,r:c.r,normal:c.n,
         points:[t0,(t0+t1)/2,t1].map(t=>G.curvePoint(c,t)),span:Math.abs(t1-t0)};
}
function edgeError(a,b){
 if(a.kind!==b.kind)return Infinity;
 const k=a.points?Math.min(max(a.points.map((x,i)=>dist(x,b.points[i]))),
                          max(a.points.map((x,i)=>dist(x,b.points.at(-1-i))))):0;
 if(a.kind==='line')return k;
 return Math.max(k,dist(a.centre,b.centre),Math.abs(a.r-b.r),axis(a.normal,b.normal),
                 Math.abs((a.span??0)-(b.span??0))*a.r);
}
function support(a,b){
 if(a.surface.type!==b.surface.type)return null;
 const s=a.surface,t=b.surface;
 if(s.type==='plane'){
  const n=a.sameSense?s.n:flip(s.n),q=b.sameSense?t.n:flip(t.n);
  return [Math.abs(dot(sub(s.p,t.p),n)),dist(n,q)];
 }
 assert(s.type==='cylinder');
 if(a.sameSense!==b.sameSense)return null;
 return [Math.max(Math.abs(s.r-t.r),norm(cross(sub(s.p,t.p),s.a))),axis(s.a,t.a)];
}
function trim(f,m){
 return f.loops.map(l=>l.coedges.map(c=>edge(m.edges.get(c.edge),m)));
}
function trimError(A,B){
 if(A.length!==B.length)return Infinity;
 const same=(X,Y)=>X.length===Y.length
  ? Math.max(max(X.map(x=>Math.min(...Y.map(y=>edgeError(x,y))))),
             max(Y.map(y=>Math.min(...X.map(x=>edgeError(x,y)))))):Infinity;
 return Math.max(max(A.map(X=>Math.min(...B.map(Y=>same(X,Y))))),
                 max(B.map(Y=>Math.min(...A.map(X=>same(X,Y))))));
}
function onSurface(q,s){
 if(s.type==='plane')return Math.abs(dot(sub(q,s.p),s.n));
 return Math.abs(norm(cross(sub(q,s.p),s.a))-s.r);
}
function displayFor(native, display){
 const C=native.faces.map(f=>({f,choices:[]}));
 for(const df of display.faces){
  const V=points(df);
  const fit=C.filter(q=>max(V.map(x=>onSurface(x,q.f.surface)))<=saveTol);
  assert.equal(fit.length,1);
  const [s]=fit;
  s.choices.push({df,V});
 }
 return C.map(({f,choices})=>{
  assert.equal(choices.length,1);
  const [{df,V}]=choices;
  let positive=0,zero=0,largestError=0;
  for(const x of V)largestError=Math.max(largestError,onSurface(x,f.surface));
  for(let j=0;j<df.triangleIndices.length;j+=3){
   const [a,b,c]=Array.from(df.triangleIndices.slice(j,j+3),k=>V[k]);
   const area2=norm(cross(sub(b,a),sub(c,a)));
   if(area2<=1e-18)zero++;
   else positive++;
  }
  let rings=null;
  if(f.surface.type==='cylinder'){
   const a=f.surface.a,c=f.surface.p,U=f.surface.x,W=cross(a,U);
   const vals=[];
   for(const x of V){
    const r=sub(x,c),h=dot(r,a),v=Math.atan2(dot(r,W),dot(r,U));
    let group=vals.find(q=>Math.abs(q.h-h)<saveTol);
    if(!group){group={h,v:[]};vals.push(group);}
    if(!group.v.some(([x])=>Math.abs(Math.atan2(Math.sin(x-v),Math.cos(x-v)))<=1e-5))group.v.push([v,x]);
   }
   rings=vals.sort((a,b)=>a.h-b.h).map(q=>{
    const v=q.v.map(([a])=>a).sort((a,b)=>a-b),theta=2*Math.PI/v.length;
    const gaps=v.map((x,i)=>(i<v.length-1?v[i+1]:v[0]+2*Math.PI)-x);
    const n=Math.round(2*Math.PI/max(gaps)),base=2*Math.PI/n,eps=1e-5;
    const off=(a,d)=>Math.abs(d-Math.round(d/a)*a);
    const offGrid=v.filter(x=>off(base,x)>eps);
    return {sectors:v.length,uniformStepRadians:theta,maxUniformSpacingErrorRadians:max(gaps.map(a=>Math.abs(a-theta))),
            baseSectors:n,baseStepRadians:base,baseHits:v.length-offGrid.length,
            maxBaseErrorRadians:max(v.filter(x=>off(base,x)<=eps).map(x=>off(base,x))),
            offGridFromMinusXRadians:offGrid.map(a=>Math.abs(Math.PI-Math.abs(a))),
            halfShiftHits:v.filter(x=>off(base,x-base/2)<=eps).length,samples:q.v};
   });
  }
  return {nativeFace:f.id,nativeType:f.surface.type,triangles:positive+zero,zero,largestError,rings};
 });
}
const out=[];
for(const id of ids){
 const A=read(p.join(root,'test files original','controlled',id,'model.SLDPRT'));
 const B=read(p.join(root,'test files new','SW2022',id,'model.SLDPRT'));
 assert.equal(A.code,15000);assert.equal(B.code,15000);assert.equal(A.m.faces.length,B.m.faces.length);
 const C=[];
 for(const fa of A.m.faces){
  const u=trim(fa,A.m);
  const candidates=B.m.faces.flatMap(fb=>{
   const t=support(fa,fb);
   if(!t||t[0]>tol||t[1]>1e-11)return [];
   const v=trimError(u,trim(fb,B.m));
   return v<=tol?[{a:fa.id,b:fb.id,support:t[0],normal:t[1],trim:v,
                   loops:u.length,edges:u.reduce((n,q)=>n+q.length,0)}]:[];
  });
  assert.equal(candidates.length,1);
  C.push(candidates[0]);
 }
 assert.equal(new Set(C.map(q=>q.b)).size,C.length);
 const a=displayFor(A.m,A.display),b=displayFor(B.m,B.display),ringChanges=[];
 for(const pair of C){
  const f=a.find(q=>q.nativeFace===pair.a),g=b.find(q=>q.nativeFace===pair.b);
  if(!f.rings)continue;
  assert.equal(f.rings.length,g.rings.length);
  const basisA=A.m.faces.find(q=>q.id===pair.a).surface;
  const basisB=B.m.faces.find(q=>q.id===pair.b).surface;
  for(const [i,r]of f.rings.entries()){
   const S=r.samples,h=dot(S[0][1],basisA.a);
   const possible=g.rings.filter(q=>Math.abs(dot(q.samples[0][1],basisA.a)-h)<1e-9);
   assert.equal(possible.length,1);
   const T=possible[0].samples,near=x=>Math.min(...T.map(([,y])=>dist(x,y)));
   const extra=T.filter(([,y])=>S.every(([,x])=>dist(x,y)>1e-9));
   const oldMissing=S.filter(([,x])=>near(x)>1e-9).length;
   const exactly=S.filter(([,x])=>T.some(([,y])=>x.every((v,k)=>Object.is(v,y[k])))).length;
   ringChanges.push({a:pair.a,b:pair.b,ring:i,nativeAxisDifference:dist(basisA.a,basisB.a),
                     nativeXDifference:dist(basisA.x,basisB.x),oldMissing,exactly,
                     maxOldToNew:max(S.map(([,x])=>near(x))),extra:extra.length});
  }
 }
 function safe(list){
  return list.map(q=>({...q,rings:q.rings?.map(({samples,...v})=>v)??null}));
 }
 out.push({control:id,files:[A.sha,B.sha],saveCode:A.code,dates:[A.date,B.date],nativeSchemas:[A.schema,B.schema],faces:C,
           display:[safe(a),safe(b)],ringChanges,counts:[a,b].map(x=>[x.reduce((n,q)=>n+q.triangles,0),x.reduce((n,q)=>n+q.zero,0)])});
}
console.log(JSON.stringify(out,null,2));
