'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const G=require(path.join(reader,'src/geom/eval.js'));
const T=1e-6,U=1e-6,P=1e-12;
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
const scale=(p,v)=>p.map(x=>x*v), plus=(p,q)=>p.map((x,i)=>x+q[i]), sub=(p,q)=>p.map((x,i)=>x-q[i]);
const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0), size=p=>Math.hypot(...p), norm=p=>scale(p,1/size(p));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function evaluate(s,u,v,polar=false){
 const d=s.values,a=norm(d.axis??d.normal),x=norm(d.x_axis),y=cross(a,x);
 if(s.type===50)return [plus(d.pvec,plus(scale(x,u),scale(y,v))),a];
 const radial=plus(scale(x,Math.cos(u)),scale(y,Math.sin(u)));
 if(s.type===51)return [plus(plus(d.pvec,scale(a,v)),scale(radial,d.radius)),radial];
 if(s.type===52){
  const R=d.radius+v*d.sin_half_angle/d.cos_half_angle;
  return [plus(plus(d.pvec,scale(a,v)),scale(radial,R)),sub(scale(radial,d.cos_half_angle),scale(a,d.sin_half_angle))];
 }
 if(s.type===53){
  const n=polar?plus(scale(radial,Math.sin(v)),scale(a,Math.cos(v))):plus(scale(radial,Math.cos(v)),scale(a,Math.sin(v)));
  return [plus(d.centre,scale(n,d.radius)),n];
 }
 const rho=d.major_radius+d.minor_radius*Math.cos(v);
 return [plus(plus(d.centre,scale(a,d.minor_radius*Math.sin(v))),scale(radial,rho)),
         plus(scale(radial,Math.cos(v)),scale(a,Math.sin(v)))];
}
function splines(live){
 const C=new Map(),S=new Map();
 const data=i=>live.get(i)?.values;
 const knots=(m,k)=>{
   const mult=data(m).mult, nums=data(k).knots;
   return nums.flatMap((n,i)=>Array.from({length:mult[i]},()=>n));
 };
 function points(v,n){
   const p=data(v.bspline_vertices).vertices,out=[],w=[];
   const k=v.vertex_dim;
   if(p.length!==n*k||(v.rational?k!==4:k!==3))throw Error('spline control width');
   for(let j=0;j<n;j++){
    const q=p.slice(j*k,j*k+k);
    if(v.rational){w.push(q[3]);out.push(q.slice(0,3).map(x=>x/q[3]));}
    else out.push(q);
   }
   return [out,v.rational?w:null];
 }
 function curve(i){
  if(C.has(i))return C.get(i);
  const q=live.get(i),v=q?.values;
  let c;
  if(q?.type===30)c={type:'line',p:v.pvec,d:norm(v.direction)};
  else if(q?.type===31)c={type:'circle',c:v.centre,n:norm(v.normal),x:norm(v.x_axis),r:v.radius};
  else if(q?.type===32)c={type:'ellipse',c:v.centre,n:norm(v.normal),x:norm(v.x_axis),r1:v.major_radius,r2:v.minor_radius};
  else if(q?.type===134){
   const b=data(v.nurbs);
   const [ctrl,weights]=points(b,b.n_vertices);
   c={type:'bspline',degree:b.degree,ctrl,weights,knots:knots(b.knot_mult,b.knots),
      closed:Boolean(b.closed),periodic:Boolean(b.periodic)};
  }else throw Error('unread swept curve');
  C.set(i,c);
  return c;
 }
 function surface(i,depth=0){
  if(depth>10)throw Error('nested offset');
  if(S.has(i))return S.get(i);
  const q=live.get(i),v=q?.values;
  let s;
  if(q?.type===50)s={type:'plane',p:v.pvec,n:norm(v.normal),x:norm(v.x_axis)};
  else if(q?.type===51)s={type:'cylinder',p:v.pvec,a:norm(v.axis),x:norm(v.x_axis),r:v.radius};
  else if(q?.type===67)s={type:'swept',curve:curve(v.section),d:norm(v.sweep)};
  else if(q?.type===60)s={type:'offset',basis:surface(v.surface,depth+1),d:v.offset};
  else if(q?.type===124){
   const b=data(v.nurbs),U=b.n_u_vertices,V=b.n_v_vertices;
   const [P,W]=points(b,U*V);
   s={type:'bspline',du:b.u_degree,dv:b.v_degree,
      ctrl:Array.from({length:U},(_,k)=>P.slice(k*V,(k+1)*V)),
      weights:W?Array.from({length:U},(_,k)=>W.slice(k*V,(k+1)*V)):null,
      ku:knots(b.u_knot_mult,b.u_knots),kv:knots(b.v_knot_mult,b.v_knots),
      uPeriodic:Boolean(b.u_periodic),vPeriodic:Boolean(b.v_periodic),
      uClosed:Boolean(b.u_closed),vClosed:Boolean(b.v_closed)};
  }else throw Error('unread offset basis');
  s.sense=v.sense==='-'?-1:1;
  S.set(i,s);
  return s;
 }
 return surface;
}

function parameters(rows,base,C){
 let value=base.base_parameter,S=base.base_scale,last=null;
 if(!Number.isFinite(value)||!Number.isFinite(S)){add(C,'invalidChartStart');return;}
 add(C,'chartOriginChecked');
 add(C,'chartOriginMatched',Number(rows[0][10]!==null&&Math.abs(rows[0][10]-value)<=P));
 for(let j=1;j<rows.length;j++){
  const d=sub(rows[j].slice(0,3),rows[j-1].slice(0,3)),len=size(d);
  if(len<=1e-15){add(C,'zeroChord');return;}
  const next=scale(d,1/len);
  if(j>1){
   const t=rows[j-1].slice(7,10),a=dot(t,last),b=dot(t,next);
   if(Math.abs(b)<=1e-9||a*b<=0){add(C,'invalidTangentProjection');return;}
   S*=a/b;
  }
  value+=S*len;last=next;
  const observed=rows[j][10];
  if(observed===null){add(C,'parameterNull');continue;}
  const miss=Math.abs(value-observed), n=j===1?'firstChartStep':'laterChartStep';
  add(C,n+'Checked');add(C,n+'Matched',Number(miss<=P));
  C.maxParameterError=Math.max(C.maxParameterError??0,miss);
 }
}
const visited=new Set(), records=[], totals={}, by={};
for(const folder of ['test files new','test files original','test files online']){
 const dir=path.join(root,folder);
 for(const name of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(path.join(dir,name)), full=createHash('sha256').update(bytes).digest('hex'), d=full.slice(0,8);
  if(visited.has(full))continue;visited.add(full);
  const map=path.join(maps,full+'.json.gz');if(!fs.existsSync(map))continue;
  const index=JSON.parse(z.gunzipSync(fs.readFileSync(map))), entries=index.streams.filter(s=>s.parts.some(k=>k.kind==='deltas'&&k.wide));
  if(!entries.length)continue;
  const all=streams(bytes);
  for(const s of entries){
   const frames=sections(all[s.name],0).out;
   for(const [j,f] of frames.entries()){
    if(f.kind!=='deltas'||!frames[j-1]||!s.parts[j]?.wide)continue;
    const a=frames[j-1],base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
    if(base.parsed.error)continue;
    const seen=new Set(),C={},errors=[];
    const result=delta(Buffer.from(f.body),base,xt,(stage,live)=>{
     const splineSurface=splines(live);
     for(const n of live.values()){
      if(n.type!==38)continue;
      const surfaces=n.values.surface.map(k=>live.get(k));
      for(const role of ['chart','start','end']){
       const q=live.get(n.values[role]),H=q?.values?.hvec;
       if(!H?.length||H[0]?.length!==11)continue;
       const key=[q.start,n.index,...surfaces.map(v=>v?.start)].join(':');
       if(seen.has(key))continue;seen.add(key);
       add(C,'wide.'+role);
       if(role==='chart')parameters(H,q.values,C);
       for(const h of H){
        const p=h.slice(0,3),t=h.slice(7,10);
        add(C,'rows');add(C,'unitTangents',Number(Math.abs(size(t)-1)<=U));
        for(let l=0;l<2;l++){
         const x=surfaces[l];if(!x){add(C,'missingSurface');continue;}
         const u=h[3+l],v=h[5+l],label=x.name??String(x.type);
         if(u===null||v===null){
          add(C,'absent.'+label);add(C,'oneCoordinateMissing',Number((u===null)!==(v===null)));
          continue;
         }
         let evaluateCurrent;
         if(x.type>=50&&x.type<=54)evaluateCurrent=(u0,v0)=>evaluate(x,u0,v0);
         else if([60,67,124].includes(x.type)){
          try{
           const s0=splineSurface(x.index);
           evaluateCurrent=(u0,v0)=>{
            const v0f=G.surfaceEval(s0,u0,v0);
            return [v0f.p,norm(cross(v0f.du,v0f.dv))];
           };
          }catch{add(C,'unreadSurface.'+label);continue;}
         }else{add(C,'untested.'+label);continue;}
         let Q,N;
         try{[Q,N]=evaluateCurrent(u,v);}
         catch{add(C,'evaluationStopped.'+label);continue;}
         const err=size(sub(p,Q)), n=Math.abs(dot(t,N));
         add(C,'positions.'+label);add(C,'positionsMatch.'+label,Number(err<=T));
         add(C,'tangentMatch.'+label,Number(n<=U));
         C['maxXYZ.'+label]=Math.max(C['maxXYZ.'+label]??0,err);
         C['maxTangentDot.'+label]=Math.max(C['maxTangentDot.'+label]??0,n);
         const w=h[4-l],Y=h[6-l];
         if(w!==null&&Y!==null){
          add(C,'swappedSlotsChecked');
          if(w===u&&Y===v)add(C,'swappedSlotsIdenticalInputs');
          try{add(C,'swappedSlotsMatch',Number(size(sub(p,evaluateCurrent(w,Y)[0]))<=T));}
          catch{add(C,'swappedSlotsEvaluationStopped');}
         }
         if(x.type===53)add(C,'spherePolarAlternativeMatch',Number(size(sub(p,evaluate(x,u,v,true)[0]))<=T));
         if(err>T&&errors.length<100)errors.push([stage.id,q.index,n.index,role,l,label,err]);
        }
       }
      }
     }
    });
    add(C,'parseErrors',Number(Boolean(result.error)));
    add(C,'pointerErrors',Number(Boolean(Object.keys(result.mismatch??{}).length)));
    const release=by[index.version]??={};
    for(const q of [totals,release])for(const [k,n] of Object.entries(C)){
     if(k.startsWith('max'))q[k]=Math.max(q[k]??0,n);
     else add(q,k,n);
    }
    records.push([d,s.id,index.version,j,C,errors]);
   }
  }
 }
}
console.log(JSON.stringify({totals,by,records:records.sort()},null,2));
