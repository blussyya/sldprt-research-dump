'use strict';

// EXP-847. Match the two saved edge charts by owning face before comparing parameters.

const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,reader,archive]=process.argv.slice(2).map(s=>path.resolve(s));
const Q=JSON.parse(fs.readFileSync(archive,'utf8'));
const P=require(path.join(reader,'src/parasolid/partition'));
const XT=require(path.join(reader,'src/parasolid/xt'));
const {topology}=require(path.join(reader,'src/parasolid/topology'));
const {build}=require(path.join(reader,'src/brep/native'));
const G=require(path.join(reader,'src/geom/eval'));
const raw=fs.readFileSync(file),hash=createHash('sha256').update(raw).digest('hex'),all=P.streams(raw);
assert.equal(hash,Q.file);
assert.deepEqual(Q.normal,[0,0,-1]);
const F=p=>[p[0],p[1],2*Q.origin[2]-p[2]],D=p=>[p[0],p[1],-p[2]];
const gap=G.dist,T=1e-9;
const bitExact=(a,b)=>a.length===b.length&&a.every((v,i)=>Object.is(v,b[i]));
function read(c){
 const s=P.sections(all['Contents/Config-0-'+c],0).out.filter(v=>v.kind==='partition');
 assert.equal(s.length,1);
 const x=XT.parse(s[0].body,true);
 assert(!x.error);
 assert.deepEqual(topology(x).errors,[]);
 return build(x).edges;
}
const A=read('StockBodies'),B=read('Partition');
assert.equal(A.size,453);assert.equal(B.size,453);

function transformUV(control,kind){
 const [u,v,z]=control;
 if(kind==='plane')return [u,-v,z];
 if(kind==='cylinder'||kind==='cone')return [2*Math.PI-u,v,z];
 assert.equal(kind,'bspline');
 return control;
}
function compareSurface(a,b){
 assert.equal(a.node,b.node);
 assert.equal(a.type,b.type);
 if(a.type==='bspline'){
  assert.deepEqual([a.du,a.dv,a.ku,a.kv,a.weights],[b.du,b.dv,b.ku,b.kv,b.weights]);
  assert.equal(a.ctrl.length,b.ctrl.length);
  let max=0;
  for(const [j,row] of a.ctrl.entries()){
   assert.equal(row.length,b.ctrl[j].length);
   for(const [k,p] of row.entries())max=Math.max(max,gap(F(p),b.ctrl[j][k]));
  }
  return max;
 }
 assert.equal(a.r,b.r);
 assert.equal(a.angle,b.angle);
 const axis=a.type==='plane'?'n':'a';
 assert(gap(D(a[axis]),b[axis])<=1e-15);
 assert(gap(D(a.x),b.x)<=1e-15);
 return gap(F(a.p),b.p);
}

const charts=[],intersections=[],counts={};
for(const [id,e] of A){
 const f=B.get(id),c=e.curve.basis??e.curve,d=f.curve.basis??f.curve;
 if(e.pcurves.length){
  assert.equal(e.pcurves.length,2);assert.equal(f.pcurves.length,2);
  assert.equal(e.pcurves[0].face,f.pcurves[1].face);
  assert.equal(e.pcurves[1].face,f.pcurves[0].face);
  assert.equal(c.type,'spcurve');assert.equal(d.type,'spcurve');
  assert.notEqual(c.surface.node,d.surface.node);
  for(const x of e.pcurves){
   const y=f.pcurves.find(q=>q.face===x.face),r=x.curve,s=y.curve;
   const p=r.basis.c2,q=s.basis.c2,u=r.basis.surface,v=s.basis.surface,k=u.type;
   const support=compareSurface(u,v);
   assert.equal(r.node,s.node);
   assert.equal(r.t0,s.t1);assert.equal(r.t1,s.t0);
   assert.equal(r.basisSense,-s.basisSense);
   assert.equal(x.sameSense,y.sameSense);
   assert(bitExact(F(r.p0),s.p1)&&bitExact(F(r.p1),s.p0));
   assert.deepEqual([p.degree,p.knots,p.weights,p.ctrl.length],[q.degree,q.knots,q.weights,q.ctrl.length]);
   const good=p.ctrl.filter((x,j)=>bitExact(transformUV(x,k),q.ctrl[j])).length;
   const noAdjust=p.ctrl.filter((x,j)=>bitExact(x,q.ctrl[j])).length;
   assert.equal(good,p.ctrl.length);
   const test=reverse=>Math.max(...Array.from({length:17},(_,j)=>{
    const a=r.t0+(r.t1-r.t0)*j/16;
    const b=reverse?s.t1+(s.t0-s.t1)*j/16:s.t0+(s.t1-s.t0)*j/16;
    return gap(F(G.curvePoint(r.basis,a)),G.curvePoint(s.basis,b));
   }));
   const error=test(true),wrong=test(false);
   assert(error<T&&wrong>T);
   const z=counts[k]??(counts[k]={charts:0,controls:0,identicalWithoutMap:0,exact:0,max:0,
     maxSupport:0,minWithoutReversal:Infinity});
   z.charts++;z.controls+=p.ctrl.length;z.identicalWithoutMap+=noAdjust;z.exact+=good;
   z.max=Math.max(z.max,error);z.maxSupport=Math.max(z.maxSupport,support);
   z.minWithoutReversal=Math.min(z.minWithoutReversal,wrong);
   charts.push([id,x.face,k,p.ctrl.length,good,error,wrong]);
  }
 }
 if(c.type!=='intersection')continue;
 assert.equal(d.type,'intersection');
 assert.equal(c.node,d.node);
 const maxSupport=Math.max(...c.surfaces.map((q,i)=>compareSurface(q,d.surfaces[1-i])));
 assert(maxSupport<T);
 assert.equal(c.chordalError,d.chordalError);
 assert.equal(c.chart.length,d.chart.length);
 const exact=c.chart.filter((p,i)=>bitExact(F(p),d.chart[i])).length;
 assert.equal(exact,c.chart.length);
 assert(bitExact(F(c.start.p),d.start.p)&&bitExact(F(c.end.p),d.end.p));
 const wrong=Math.max(...c.chart.map((p,i)=>gap(F(p),d.chart[c.chart.length-1-i])));
 assert(wrong>T);
 intersections.push([id,c.chart.length,exact,maxSupport,wrong]);
}
assert.equal(charts.length,40);assert.equal(new Set(charts.map(r=>r[0])).size,20);
assert.equal(intersections.length,42);assert.equal(intersections.reduce((n,r)=>n+r[2],0),129);
console.log(JSON.stringify({file:Q.file,charts,intersections,counts}));
