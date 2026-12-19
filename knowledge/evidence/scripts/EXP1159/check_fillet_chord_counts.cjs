'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,report,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),{build}=require(reader+'/src/brep/native'),
 G=require(reader+'/src/geom/eval'),{edgePath}=require(reader+'/src/brep/volume');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},out=[];
const read=f=>JSON.parse(fs.readFileSync(f));
const w=new Map(),chart=new Map(),key=(f,s,p,e)=>[f,s,p,e].join(':');
for(const q of read(source))for(const t of q.checked)if(t.result.chart)chart.set(key(q.file,q.stream,q.parent,t.edge),t.result.chart);
for(const q of read(report)){
 const rows=q.rows.flatMap(r=>{
  if(r.checks.length!==1)return [];
  const [c]=r.checks;
  if(c.gridError>4e-5||c.endRows!==c.vertices)return [];
  const {checks,...a}=r;
  return [{...a,angle:c.angle,observed:c.size,chart:chart.get(key(q.file,r.stream,r.parent,r.edge))}];
 });
 if(rows.length)w.set(q.file,rows);
}
 function box(M,body){
  const faces=M.faces.filter(f=>body===undefined||f.body===body),ids=[...new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(q=>q.edge))))],
   supports=[...new Set(faces.map(f=>f.surface.type))].sort(),curves=new Set(),E=[];
  let bounded=faces.every(f=>['plane','cone','cylinder'].includes(f.surface.type)&&f.loops.length);
  for(const id of ids){
   const edge=M.edges.get(id),basis=edge.curve.type==='trimmed'?edge.curve.basis:edge.curve;
   curves.add(basis.type);
   for(const i of edge.v??[]){const v=M.vertices.get(i);if(v)E.push(v.p);}
   if(basis.type==='line'&&(edge.v?.length??0)>=2)continue;
   if(basis.type!=='circle'&&basis.type!=='ellipse'){bounded=false;continue;}
   let path;
   try{path=edgePath(edge,M.vertices);}catch{bounded=false;continue;}
   const {c,t0,t1}=path,[a,b]=[t0,t1].sort((x,y)=>x-y);
   if(!Number.isFinite(a+b)||b-a>4*Math.PI){bounded=false;continue;}
   const v=c.type==='circle'?[c.r,c.r]:[c.r1??c.a,c.r2??c.b],Y=G.cross(c.n,c.x);
   E.push(G.curvePoint(c,a),G.curvePoint(c,b));
   for(let j=0;j<3;j++){
    const t=Math.atan2(Y[j]*v[1],c.x[j]*v[0]);
    for(let k=Math.ceil((a-t)/Math.PI);k<=Math.floor((b-t)/Math.PI);k++)E.push(G.curvePoint(c,t+k*Math.PI));
   }
  }
  if(!E.length)return {supports,curves:[...curves].sort(),bounded:false,diagonal:null};
  const dims=[0,1,2].map(k=>Math.max(...E.map(p=>p[k]))-Math.min(...E.map(p=>p[k])));
  return {supports,curves:[...curves].sort(),bounded:bounded&&dims.every(Number.isFinite),diagonal:Math.hypot(...dims),dims};
 }

function chartDiagonal(c){
 const d=c.axis,y=G.cross(d,c.u),theta=Math.atan2(G.dot(c.v,y),G.dot(c.v,c.u));
 const lo=Math.min(0,theta),hi=Math.max(0,theta);
 const values=[];
 for(const S of c.cuts){
  const n=S.normal,X=G.mul(G.sub(c.u,G.mul(d,G.dot(n,c.u)/G.dot(n,d))),c.radius),
        Y=G.mul(G.sub(y,G.mul(d,G.dot(n,y)/G.dot(n,d))),c.radius),O=G.add(c.origin,G.mul(d,S.height));
  const point=a=>G.add(O,G.add(G.mul(X,Math.cos(a)),G.mul(Y,Math.sin(a))));
  values.push(point(lo),point(hi));
  for(let j=0;j<3;j++){
   const a=Math.atan2(Y[j],X[j]);
   for(let k=Math.ceil((lo-a)/Math.PI);k<=Math.floor((hi-a)/Math.PI);k++)values.push(point(a+k*Math.PI));
  }
 }
 const L=[0,1,2].map(k=>Math.max(...values.map(p=>p[k]))-Math.min(...values.map(p=>p[k])));
 return Math.hypot(...L);
}
const ceil=x=>Math.ceil(x-1e-10);
function predict(diag,q,factor,r,a){
 const d=factor*diag/(6+1.6*q);
 const angularFloor=ceil(a/(Math.PI/12)),ag=2*Math.acos(Math.max(-1,Math.min(1,1-d/r)));
 return Math.max(angularFloor,ceil(a/ag));
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),rows=w.get(h);
 if(!rows)continue;w.delete(h);
 const S=Object.fromEntries(Object.entries(P.streams(b,codec)).filter(([x])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(x)));
 const primary=P.extractPrimary(b,S,codec),native=P.assemble(S,primary.name,codec,{}).parsed;
 if(native.error){out.push({file:h,unreadable:rows.length});continue;}
 const M=build(native),B=new Map(),whole=box(M,undefined),proof=[];
 for(const {chart,...r}of rows){
  const F=M.faces.filter(f=>{
   const s=f.surface;
   return f.displayId===r.displayId&&s.type==='cylinder'&&Math.abs(s.r-r.radius)<=1e-9&&
    G.norm(G.cross(s.a,chart.axis))<=1e-9&&G.norm(G.cross(G.sub(s.p,chart.origin),chart.axis))<=1e-9;
  });
  if(F.length!==1){proof.push({...r,noFace:F.length});continue;}
  const [f]=F;
  if(!B.has(f.body))B.set(f.body,box(M,f.body));
  const boxBody=B.get(f.body);
  const fit=(D)=>D>0?Object.fromEntries([.025,.05].map(f=>{
    const scores=Array.from({length:105},(_,i)=>i+1).filter(q=>predict(D,q,f,r.radius,r.angle)===r.observed);
    return [f,{comesFrom95:scores.includes(95),at95:predict(D,95,f,r.radius,r.angle),any:scores}];
   })):{};
  const localDiagonal=chartDiagonal(chart);
  proof.push({...r,body:f.body,box:boxBody,localDiagonal,localFits:fit(localDiagonal),bodyFits:fit(boxBody.diagonal),wholeFits:fit(whole.diagonal)});
 }
 out.push({file:h,code:rows[0].code,whole,rows:proof});
}
if(w.size)throw Error('missing fixtures');
console.log(JSON.stringify(out,null,1));
