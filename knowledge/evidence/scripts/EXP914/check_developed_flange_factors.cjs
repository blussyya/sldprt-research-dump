'use strict';

const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_flange_factors.py'),root,maps]));
const B=require('../EXP880/checked-native.json'),C=require('../EXP882/checked-profiles.json');
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{edgePath}=require(reader+'/src/brep/volume');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const {sub,add,dot,mul,cross,unit,dist}=G;
const out=[],T=1e-9;
const width=(u,V)=>{const w=V.map(x=>dot(u,x));return Math.max(...w)-Math.min(...w);};
const ordered=(a,b)=>[Math.min(a,b),Math.max(a,b)];
const error=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));

function check(p,q,profile,J,K){
 const old=J.edges.get(q.oldEdge),[a,b]=old.v.map(i=>J.vertices.get(i).p),U=unit(sub(b,a)),O=mul(add(a,b),0.5);
 const bodies=J.faces.filter(f=>f.body===q.earlier.body);
 const E=new Set(bodies.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
 const vertices=[...new Set([...E].flatMap(i=>J.edges.get(i).v??[]))].map(i=>J.vertices.get(i).p);
 const inner=K.faces.find(f=>f.id===q.clips[0].face),outer=K.faces.find(f=>f.id===q.clips[1].face);
 assert(inner?.surface.type==='cylinder'&&outer?.surface.type==='cylinder');
 const I=inner.surface,O2=outer.surface;
 const axial=sub(I.p,O),N=unit(sub(axial,mul(U,dot(axial,U))));
 const V=unit(cross(U,N)),thickness=O2.r-I.r;
 const tip=K.faces.find(f=>f.id===profile.tipFace);
 assert(tip?.surface.type==='plane'&&Math.abs(dot(tip.surface.n,N))>1-1e-12);
 const rise=dot(N,sub(tip.surface.p,O)),axisHeight=dot(N,axial),straight=rise-axisHeight;
 assert(Math.abs(thickness-q.thickness)<T);
 assert(Math.abs(I.r-p.radiusMetres)<T&&Math.abs(axisHeight-I.r)<T);
 const arcs=inner.loops.flatMap(l=>l.coedges.map(k=>K.edges.get(k.edge))).filter(e=>e.curve?.type==='circle');
 const angles=arcs.map(e=>{const q=edgePath(e,K.vertices);return Math.abs(q.t1-q.t0);});
 assert(angles.length>=2&&angles.every(v=>Math.abs(v-Math.PI/2)<1e-12));
 const bend=angles[0],long=width(U,vertices),deep=width(V,vertices);
 const oldBox=ordered(...p.earlierWidthMetres),box=ordered(...p.widthMetres);
 const formula=Kfactor=>straight+(I.r+Kfactor*thickness)*bend;
 const exact=Kfactor=>ordered(long,deep+formula(Kfactor));
 const k=p.factor,baseline=error(exact(k),box),half=error(exact(0.5),box),larger=error(exact(k+0.001),box);
 const fromBox=error(ordered(oldBox[0]+formula(k),oldBox[1]),box);
 const otherBox=error(ordered(oldBox[0],oldBox[1]+formula(k)),box);
 return {...p,earlier:q.earlier,later:q.later,tip:tip.id,axis:[inner.id,outer.id],arcs:arcs.map(e=>e.id),
     nativeThicknessMetres:thickness,nativeEarlierWidths:ordered(long,deep),arcRadians:bend,nativeStraightMetres:straight,
     nativeTipHeightMetres:rise,nativeExtensionMetres:formula(k),baselineErrorMetres:baseline,halfErrorMetres:half,
     shiftedFactorErrorMetres:larger,earlierArchivedWidthControlMetres:Math.min(fromBox,otherBox)};
}
const todo=new Map(A.map(q=>[q.file,q]));
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file))continue;
 const raw=fs.readFileSync(p.join(root,file)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 const r=todo.get(sha);
 if(!r)continue;
 todo.delete(sha);
 const proof=B.find(q=>q.file===sha),profile=C.find(q=>q.file===sha);
 const S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 const bytes=Buffer.from(S[0].body),parsed=X.parse(bytes,true),scoped=new Map();
 const D=delta(Buffer.from(S[1].body),{bytes,parsed},X,(g,L)=>{
  if(g.id===proof.earlier.state||g.id===proof.later.state){
   scoped.set(g.id,{g,native:build({...parsed,nodes:[...L.values()]})});
  }
 });
 assert(!D.error&&!Object.keys(D.mismatch??{}).length&&scoped.size===2);
 const J=scoped.get(proof.earlier.state),K=scoped.get(proof.later.state);
 assert.equal(K.g.to,J.g.id);
 out.push(check(r,proof,profile,J.native,K.native));
}
assert.equal(todo.size,0);
const passes=out.filter(x=>x.baselineErrorMetres<T);
assert.equal(passes.length,2);
assert(passes.every(x=>x.halfErrorMetres>T&&x.shiftedFactorErrorMetres>T));
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,2));
