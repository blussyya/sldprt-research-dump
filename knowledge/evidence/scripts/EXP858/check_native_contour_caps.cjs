'use strict';

// EXP-858. Test the copied contours against an earlier annulus and the next native cap.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_copied_contours.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {dist,add,mul,sub,dot,unit}=G,T=1e-9;
function raw(){
 for(const file of fs.readdirSync(p.join(root,'test files online'),{recursive:true})){
  if(!p.basename(file).startsWith(A.file.slice(0,8)))continue;
  const b=fs.readFileSync(p.join(root,'test files online',file));
  if(createHash('sha256').update(b).digest('hex')===A.file)return b;
 }
 throw Error('fixture not found');
}
const S=P.streams(raw()),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const name=ix.streams[A.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const parts=P.sections(Buffer.from(S[name]),0).out, found=new Map();
const owned=(state,role)=>{
 const N=new Map(state.nodes.map(t=>[t.index,t]));
 return state.nodes.filter(n=>n.type===81&&N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string
  ==='LAST_BODY_MODIFYING_FEATURE_ID'&&n.values.fields.some(f=>N.get(f)?.type===82&&
   N.get(f).values.values?.length===1&&N.get(f).values.values[0]===role)).map(n=>n.values.owner);
};
for(const [i,s] of parts.entries()){
 if(s.kind!=='partition'||parts[i+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
 assert(!parsed.error);
 const d=delta(Buffer.from(parts[i+1].body),{bytes,parsed},X,(g,n)=>{
  if(g.id!==2864&&g.id!==2847)return;
  assert(!found.has(g.id));
  const read={...parsed,nodes:[...n.values()]};
  assert.deepEqual(topology(read).errors,[]);
  const [B]=owned(read,g.id===2864?128:57);
  assert.equal(B,2);
  found.set(g.id,{to:g.to,M:build(read),body:B});
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
const now=found.get(2864),prior=found.get(2847);
assert.equal(now.to,2847);
const N=unit(sub(A.end,A.start)),Z=(v)=>dot(v,N),u=A.chord[0][0];
assert.deepEqual(N,[0,0,1]);
assert(Object.is(Z(A.start)+A.depth,Z(A.end)));
const pface=prior.M.faces.find(f=>f.body===prior.body&&f.id===258);
assert.equal(pface.surface.type,'plane');assert.equal(pface.loops.length,2);
const circles=pface.loops.flatMap(l=>l.coedges.map(k=>prior.M.edges.get(k.edge))).sort((a,b)=>b.curve.r-a.curve.r);
assert.deepEqual(circles.map(e=>e.id),[240,203]);
assert(circles.every(e=>e.curve.type==='circle'&&!e.v&&Object.is(Z(e.curve.c),Z(pface.surface.p))));
assert.equal(A.sourceCentre[0],0);assert.equal(A.sourceCentre[1],0);
const radius=Math.hypot(...A.radiusPoint);
assert(Math.abs(radius-circles[0].curve.r)<1e-17);
function model(r,c,flip){
 const h=u-c[0],y=flip?Math.sqrt(r*r-h*h):r;
 const [lo,hi]=flip?[h,r]:[-r,h];
 return [c[0]+(lo+hi)/2,c[1],Z(c),Math.hypot(hi-lo,2*y)];
}
const table=A.boxes.map(([a,b,stored,k],i)=>{
 const e=circles[i],r=e.curve.r,c=e.curve.c;
 const test=model(r,c,false),other=model(r,c,true);
 const boxError=q=>Math.max(...q.map((v,j)=>Math.abs(v-stored[j])));
 const err=boxError(test);
 assert(test.every((v,j)=>Object.is(v,stored[j])));
 const reversed=boxError(other),swapped=boxError(model(circles[1-i].curve.r,c,false));
 assert(err<T&&reversed>1e-4&&swapped>1e-4);
 return {short:a,nested:b,circle:e.id,radius:r,selector:k,boxError:err,flippedSideError:reversed,swappedRadiusError:swapped};
});
const base=prior.M.faces.filter(f=>f.body===prior.body&&f.surface.type==='plane'&&Math.abs(dot(f.surface.n,N))===1&&Object.is(Z(f.surface.p),Z(A.start)));
assert.deepEqual(base.map(f=>f.id),[1]);
assert(!prior.M.faces.some(f=>f.body===prior.body&&f.surface.type==='plane'&&Math.abs(dot(f.surface.n,N))===1&&Object.is(Z(f.surface.p),Z(A.end))));
const caps=now.M.faces.filter(f=>f.body===now.body&&f.surface.type==='plane'&&Math.abs(dot(f.surface.n,N))===1&&Object.is(Z(f.surface.p),Z(A.end)));
assert.deepEqual(caps.map(f=>f.id),[325]);
const f=caps[0];assert.equal(f.loops.length,1);
const features=f.loops[0].coedges.map(k=>now.M.edges.get(k.edge));
const [line,circle]=features;
assert.equal(line.curve.type,'line');assert.equal(circle.curve.type,'circle');
assert.deepEqual([line.id,circle.id],[307,308]);
assert(Object.is(circle.curve.r,circles[0].curve.r));
const endpoints=A.chord.map(([x,y])=>[x,y,Z(A.end)]),obs=line.v.map(v=>now.M.vertices.get(v).p);
const maxErr=Math.max(...obs.map(v=>Math.min(...endpoints.map(q=>dist(q,v)))));
assert(maxErr<T);
const arc=edgePath(circle,now.M.vertices),span=Math.abs(arc.t1-arc.t0);
assert(Math.abs(span-4*Math.PI/3)<1e-12);
const midpoint=G.curvePoint(arc.c,(arc.t0+arc.t1)/2);
assert(dist(midpoint,[-circle.curve.r,0,Z(A.end)])<1e-15);
const capSides=c=>c.loops[0].coedges.map(e=>e.edge);
assert(caps.every(x=>capSides(x).length===2));
const result={file:A.file,prior:2847,next:2864,priorFeature:57,nextFeature:128,sourceProfile:48,
              nativeAnnulus:pface.id,table,sourceBase:base[0].id,cap:f.id,edgeIds:[line.id,circle.id],
              depth:A.depth,arcRadians:span,maxEndpointError:maxErr,
              clippedCircleOnly:true,newFaces:[...now.M.faces].filter(x=>x.body===now.body&&
               !prior.M.faces.some(t=>t.body===prior.body&&t.id===x.id)).map(q=>q.id).sort((a,b)=>a-b)};
console.log(JSON.stringify({result,fields:A.fields}));
