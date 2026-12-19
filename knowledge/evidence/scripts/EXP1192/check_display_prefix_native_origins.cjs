'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync},eps=1e-9;
const stats={},out=[],W=new Map();
const count=(k,v=1)=>stats[k]=(stats[k]??0)+v;
const tests=['raw','negated','rotated','inverse','rotatedNegated','inverseNegated','rotatedNegatedPlusOneMicrometre','shiftMinus4','shiftMinus2','shiftPlus2','shiftPlus4'];
const valid=q=>q.every(Number.isFinite)&&Math.hypot(...q)>1e-10&&Math.hypot(...q)<1e5;
for(const q of JSON.parse(fs.readFileSync(proof)).rows){
 if(q[10]===null||q[10]<=1e-10)continue;
 const [h,i,c,a,z]=q;
 if(!W.has(h))W.set(h,new Map());
 const A=W.get(h);
 if(!A.has(i))A.set(i,[]);
 A.get(i).push({h,i,c,a,z,oblique:q[9]});
}
function queries(b,a){
 const read=q=>[b.readDoubleLE(q),b.readDoubleLE(q+8),b.readDoubleLE(q+16)];
 const v=read(a-41),p=a-113,R=[read(p),read(p+24),read(p+48)];
 const T=R.map((_,i)=>R.map(a=>a[i]));
 const dot=(x,y)=>x.reduce((s,v,i)=>s+v*y[i],0),neg=v=>v.map(x=>-x);
 const A=R.map(u=>dot(u,v)),B=T.map(u=>dot(u,v)),C=neg(A);
 return [v,neg(v),A,B,C,neg(B),[C[0]+1e-6,C[1],C[2]],...[-4,-2,2,4].map(q=>read(a-41+q))];
}
const key=p=>p.map(q=>Math.floor(q/eps));
function inspect(nodes,Q,out,stage){
 const keys=new Map(),circles=new Map(),N=new Map(nodes.map(n=>[n.index,n]));
 let n=0;
 for(const v of nodes){
  if(v.type!==18)continue;
  const a=N.get(v.values.point)?.values?.pvec;
  if(!a||!a.every(Number.isFinite))continue;
  const k=key(a).join(':');
  if(!keys.has(k))keys.set(k,[]);
  keys.get(k).push([v.values.node_id??v.index,a]);n++;
 }
 if(!n)return;
 for(const e of nodes){
  if(e.type!==16)continue;
  let v=N.get(e.values.curve),depth=0;
  while(v?.name==='TRIMMED_CURVE'&&depth++<4)v=N.get(v.values.basis_curve);
  if(v?.name!=='CIRCLE'||!valid(v.values.centre)||!(v.values.radius>0))continue;
  const k=key(v.values.centre).join(':');
  if(!circles.has(k))circles.set(k,[]);
  circles.get(k).push([e.values.node_id??e.index,v.values.centre,v.values.radius,v.values.normal]);
 }
 function centreHit(q,scalar,R){
  if(!valid(q))return [];
  const [a,b,c]=key(q),hit=[];
  for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
   for(const [id,p,r,n]of circles.get([a+x,b+y,c+z].join(':'))??[]){
    const e=Math.hypot(...p.map((v,i)=>v-q[i]));
    if(e<=eps){
     const u=[R[0][2],R[1][2],R[2][2]],v=R[2];
     const align=x=>n&&Math.abs(Math.abs(n.reduce((s,y,i)=>s+y*x[i],0))-1)<=1e-12;
     hit.push([id,e,r,Math.abs(r-scalar)<=eps,Math.abs(2*r-scalar)<=eps,Boolean(align(u)),Boolean(align(v))]);
    }
   }
  }
  return hit.sort((a,b)=>Number(b[3]||b[4])-Number(a[3]||a[4])||a[1]-b[1]||a[0]-b[0]);
 }

 for(const u of Q){
  const t=out.get(u.z)??{built:0,checks:Array.from({length:tests.length},()=>null),centres:Array(7).fill(null),numCircles:0};
  t.built++;
  t.numCircles+=circles.size;
  const ct=[u.points[4],u.points[6],u.points[0],u.points[1],u.points[2],u.points[3],u.points[5]];
  for(const [i,q]of ct.entries()){
   if(t.centres[i]&&t.centres[i][1].some(v=>v[3]||v[4]))continue;
   const hit=centreHit(q,u.scalar,u.rotation);
   if(hit.length&&(!t.centres[i]||hit.some(v=>v[3]||v[4])))
    t.centres[i]=[stage,hit.slice(0,8)];
  }
  out.set(u.z,t);

  for(const [j,q]of u.points.entries()){
   if(!valid(q)||t.checks[j])continue;
   const [a,b,c]=key(q),hit=[];
   for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
    const k=[a+x,b+y,c+z].join(':');
    for(const [id,p]of keys.get(k)??[]){
     const e=Math.hypot(...p.map((v,i)=>v-q[i]));
     if(e<=eps)hit.push([id,e]);
    }
   }
   if(hit.length)t.checks[j]=[stage,hit.sort((a,b)=>a[1]-b[1]||a[0]-b[0]).slice(0,4)];
  }
 }
}
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(b).digest('hex'),A=W.get(h.slice(0,8));
 if(!A)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 for(const [i,rows]of A){
  const a=M.streams.find(x=>x.id===i),s=a.name;
  const raw=S[s.replace(/-ResolvedFeatures$/,'-Partition')]??S[s.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const slices=[];
  for(const [x,y,k,j,o]of M.spans){
   if(j!==i)continue;
   if(k==='deflate')slices.push([0,z.inflateRawSync(b.subarray(x,y))]);
   if(k==='stream'||k==='miniStream')slices.push([o,b.subarray(x,y)]);
  }
  const F=Buffer.concat(slices.sort((a,b)=>a[0]-b[0]).map(q=>q[1]));
  if(a.n!==F.length)throw Error('wrong stream length');
  const Q=rows.map(q=>{
   const o=q.z-113,R=[0,24,48].map(d=>[0,8,16].map(k=>F.readDoubleLE(o+d+k)));
   return {...q,points:queries(F,q.z),scalar:Math.abs(F.readDoubleLE(q.a)),rotation:R};
  }),outByRecord=new Map();
  if(raw){
   const sections=P.sections(raw,0,codec).out;
   for(const [k,s]of sections.entries()){
    if(s.kind!=='partition')continue;
    const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    inspect(parsed.nodes,Q,outByRecord,[k,null]);
    if(sections[k+1]?.kind!=='deltas')continue;
    const trial=new Map();
    const replay=delta(Buffer.from(sections[k+1].body),{bytes,parsed},XT,(g,live)=>inspect([...live.values()],Q,trial,[k,g.id]));
    if(replay.error||Object.keys(replay.mismatch??{}).length){count('unverifiedReplay');continue;}
    for(const [z,newer]of trial){
     const raw=outByRecord.get(z);
     if(!raw){outByRecord.set(z,newer);continue;}
     raw.built+=newer.built;
     raw.numCircles+=newer.numCircles;
     raw.centres=raw.centres.map((v,j)=>!v||newer.centres[j]?.[1].some(q=>q[3]||q[4])&&!v[1].some(q=>q[3]||q[4])?newer.centres[j]??v:v);

     raw.checks=raw.checks.map((v,j)=>v??newer.checks[j]);
    }
   }
  }
  for(const q of rows){
   count('records');
   const s=outByRecord.get(q.z);
   if(!s)continue;
   count('readable');
   count('obliqueReadable',Number(q.oblique));
   const matches=[];
   for(const [j,v]of s.checks.entries()){
    if(!v)continue;
    count(tests[j]);count(tests[j]+'Oblique',Number(q.oblique));
    matches.push([tests[j],...v]);
   }
   count('anyUnshifted',Number(s.checks.slice(0,6).some(Boolean)));
   count('hasNativeCircles',Number(s.numCircles>0));
   count('rotatedNegatedUniqueWorldPoint',Number(Boolean(s.checks[4])&&!s.checks.slice(0,6).some((v,j)=>j!==4&&v)));
   for(const [j,m]of s.centres.entries()){
    if(!m)continue;
    const type=['rotatedNegatedCentre','shiftedCentre','rawCentre','negatedCentre','rotatedCentre','inverseCentre','inverseNegatedCentre'][j];
    count(type);
    count(type+'AndRadius',Number(m[1].some(x=>x[3])));
    count(type+'AndDiameter',Number(m[1].some(x=>x[4])));
    count(type+'AndRadiusNormalColumn',Number(m[1].some(x=>x[3]&&x[5])));
    count(type+'AndRadiusNormalRow',Number(m[1].some(x=>x[3]&&x[6])));
   }
   if(matches.length||s.centres.some(Boolean))out.push([q.h,q.i,q.c,q.a,q.z,q.oblique,s.built,matches,s.centres]);
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({stats,hits:out.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3])},null,1));
