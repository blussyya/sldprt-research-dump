'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native')),G=require(path.join(src,'geom/eval'));
const D=require(path.join(src,'display'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const d=(a,b)=>Math.hypot(...a.map((q,k)=>q-b[k]));
const TAU=2*Math.PI;
const mod=(x,m)=>x-m*Math.floor(x/m);
function inverseBranches(s,p){
 const v=G.sub(p,s.c),x=G.dot(v,s.x),y=G.dot(v,G.cross(s.a,s.x)),h=G.dot(v,s.a),rho=Math.hypot(x,y),u=Math.atan2(y,x);
 const draft=[{u,v:Math.atan2(h,rho-s.R)},{u:u+Math.PI,v:Math.atan2(h,-rho-s.R)}];
 return draft.map((q,k)=>[d(G.surfaceEval(s,q.u,q.v).p,p),k,q]).sort((a,b)=>a[0]-b[0]);
}
const source=path.resolve(process.argv[3]),raw=fs.readFileSync(source);
const all=P.streams(raw,codec),primary=P.extractPrimary(raw,all,codec);
const m=N.build(P.assemble(all,primary.name,codec,{}).parsed);
const faces=D.parseSLDPRT(raw,zlib.inflateRawSync,zlib.inflateSync).faces;
const sha=require('node:crypto').createHash('sha256').update(raw).digest('hex');
const t={face:46};
if(!sha.startsWith('13821a96'))throw Error('Expected the held-out pole comparison source');
 {
  const face=m.faces.find(f=>f.displayId===t.face&&f.surface.type==='torus');
  const s=face.surface,loops=face.loops.filter(l=>l.vertex&&!l.coedges.length);
  const id=loops[0].vertex,pole=m.vertices.get(id).p,bar=1e-7;
  const expected=new Set(face.loops.flatMap(l=>l.coedges.map(c=>m.edges.get(c.edge)?.displayId).filter(Boolean)));
  const exact=faces.filter(f=>{
   const v=new Set(f.edgeAnnotations.map(x=>x.id).filter(Boolean));
   return expected.size===v.size&&v.size>0&&[...expected].every(x=>v.has(x));
  });
  if(exact.length!==1)throw Error('Expected one face with the native edge labels');
  const [f]=exact,poles=[];
  for(let i=0;i<f.vertexCount;i++){
   const p=Array.from(f.vertices.slice(3*i,3*i+3));
   if(d(p,pole)<bar){
    poles.push(i);
   }
  }

  const phi=-Math.acos(-s.R/s.r),D=TAU/72;
  const ring=face.loops.find(l=>l.coedges.length);
  const curve=m.edges.get(ring.coedges[0].edge).curve;
  const seen=new Set(poles),vf=i=>Array.from(f.vertices.slice(3*i,3*i+3));
  const end=G.curvePoint(curve,0),rimV=inverseBranches(s,end)[0][2].v;
  const steps=5,delta=(rimV-phi)/steps;
  const items=new Map();
  for(let i=0;i<f.vertexCount;i++){
   if(seen.has(i))continue;
   const p=vf(i),[, ,q]=inverseBranches(s,p)[0],u=mod(q.u,TAU),j=Math.round((q.v-phi)/delta),k=mod(Math.round(u/D),72);
   if(j>0&&j<steps)items.set([j,k].join(':'),p);
  }
  function next(x,sign){
   if(x===0)return sign*1.401298464324817e-45;
   const b=Buffer.alloc(4);b.writeFloatLE(x);let n=b.readUInt32LE();
   n+=(x>0?1:-1)*sign;b.writeUInt32LE(n);
   return b.readFloatLE();
  }
  const code=(j,k)=>[j,k].join(':');
  function interval(j,k,i){
   const v=phi+j*delta,R=s.R+s.r*Math.cos(v),o=s.c[i]+s.r*Math.sin(v)*s.a[i];
   const x=items.get(code(j,k))[i];
   return [(0.5*(x+next(x,-1))-o)/R,(0.5*(x+next(x,1))-o)/R];
  }
  function intersect(ls){return [Math.max(...ls.map(x=>x[0])),Math.min(...ls.map(x=>x[1]))];}
  const axes=[];
  for(const k of [0,18,36,54]){
   const v=G.surfaceEval(s,k*D,phi+delta).p;
   for(let i=0;i<3;i++)if(Math.abs(v[i])<1e-14)axes.push([k,i]);
  }
  const trials=[];
  for(const hold of [1,2,3,4,0]){
   const intervals=axes.map(([k,i])=>{
    const q=intersect([1,2,3,4].filter(j=>j!==hold).map(j=>interval(j,k,i)));
    return {k,i,fit:q[0]<=q[1],width:q[1]-q[0],mid:(q[0]+q[1])/2};
   });
   const passes=[];
   for(const j of (hold?[hold]:[1,2,3,4])){
    const v=phi+j*delta,R=s.R+s.r*Math.cos(v);
    let matches=0;
    for(const {k,i,fit,mid} of intervals){
     if(!fit)continue;
     const q=s.c[i]+s.r*Math.sin(v)*s.a[i]+R*mid;
     matches+=Math.fround(q)===items.get(code(j,k))[i];
    }
    passes.push([j,matches]);
   }
   trials.push({heldRow:hold,fit:intervals.filter(q=>q.fit).length,passes,intervals:intervals.map(q=>[q.k,q.i,q.width])});
  }
  const out={sha,face:t.face,axes,trials};
  console.log(JSON.stringify(out));
}
