'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]);
const scl=(a,e)=>a.map(x=>x*e),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const unit=a=>scl(a,1/Math.hypot(...a)),dist=(a,b)=>Math.hypot(...sub(a,b));
const xyz=([x,z],y)=>[x,y,z];
const wrap=P=>P.map((q,i)=>[q,P[(i+1)%P.length]]);
const line=(a,b)=>({type:'line',a,b});
const arc=(a,b,c,r,n=[0,1,0])=>({type:'circle',a,b,c,r,n});
const ring=(c,r)=>({type:'circle',a:null,b:null,c,r});

function owner(P){
 const N=new Map(P.nodes.map(x=>[x.index,x])),data=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  const a=data.get(n.values.owner)??{};
  a[k]=v[0];
  data.set(n.values.owner,a);
 }
 return data;
}

function corners(P,r){
 const J=P.map((v,i)=>{
  const before=unit(sub(P[(i+P.length-1)%P.length],v)),after=unit(sub(P[(i+1)%P.length],v));
  if(Math.abs(dot(before,after))>A)throw Error('profile corner is not square');
  return {v,in:add(v,scl(before,r)),out:add(v,scl(after,r)),c:add(v,scl(add(before,after),r))};
 });
 if(wrap(J).some(([a,b],i)=>dist(a.v,b.v)<=2*r+T))throw Error('rounded footprint overlaps itself');
 return J;
}

function cap(J,y,r){
 return wrap(J).flatMap(([a,b])=>[arc(xyz(a.in,y),xyz(a.out,y),xyz(a.c,y),r),line(xyz(a.out,y),xyz(b.in,y))]);
}

function cook(pred,radius){
 const E=[],rounds=[],plate=[],anchor=[];
 const L=pred.polygons.map(([j,i,g,Q,open,d,natural,ports])=>{
  const J=corners(Q,radius), here=pred.byOrdinal[j];
  return {j,J,ports,here};
 });
 for(const {j,J,ports,here} of L){
  const U=cap(J,pred.tip,radius), V=cap(J,pred.baseTop,radius);
  E.push({k:'top',j,trim:[U]});
  for(const [i,[a,b]] of wrap(J).entries()){
   const b0=xyz(a.in,pred.baseTop),b1=xyz(a.out,pred.baseTop),
     t0=xyz(a.in,pred.tip),t1=xyz(a.out,pred.tip);
   E.push({k:'rounding',j,i,row:here[i],r:radius,c:a.c,trim:[
    [V[2*i],line(b1,t1),U[2*i],line(t0,b0)] ]});
   rounds.push({row:here[i],p:xyz(a.v,pred.baseTop),q:xyz(a.v,pred.tip)});
   const outer=ports.some(([u,v])=>Math.min(Math.max(dist(u,a.v),dist(v,b.v)),Math.max(dist(u,b.v),dist(v,a.v)))<=T);
   if(outer){
    plate.push({line:V[i*2+1],add:V.filter((_,k)=>k!==i*2+1)});
   }else{
    const x=xyz(a.out,pred.baseTop),y=xyz(b.in,pred.baseTop),
      u=xyz(a.out,pred.tip),v=xyz(b.in,pred.tip);
    E.push({k:'wall',j,trim:[[line(x,y),line(y,v),line(v,u),line(u,x)]]});
   }
  }
  if(!ports.length)anchor.push(V);
 }
 if(plate.length!==6||anchor.length!==18)throw Error('wrong outer placement count');
 const exterior=[];
 for(const [a,b] of wrap(pred.base)){
  const w=sub(b,a),len=Math.hypot(...w),D=unit(w);
  const pos=t=>add(a,scl(D,t)),z=q=>[q[0],q[2]],where=q=>dot(sub(z(q),a),D);
  const use=plate.filter(({line:e})=>dist(pos(where(e.a)),z(e.a))<=T&&dist(pos(where(e.b)),z(e.b))<=T);
  const breaks=use.map(({line:e})=>[where(e.a),where(e.b)].sort((x,y)=>x-y)).sort((x,y)=>x[0]-y[0]);
  let last=0;
  for(const [x,y] of breaks){
   if(x<last-T||y>len+T)throw Error('rounded openings overlap');
   if(x>last+T)exterior.push(line(xyz(pos(last),pred.baseTop),xyz(pos(x),pred.baseTop)));
   last=y;
  }
  if(last<len-T)exterior.push(line(xyz(pos(last),pred.baseTop),xyz(b,pred.baseTop)));
  const P=[xyz(a,0),xyz(b,0),xyz(b,pred.baseTop)];
  for(const [x,y] of [...breaks].reverse()){
   for(const [h,l] of [[y,pred.baseTop],[y,pred.tip],[x,pred.tip],[x,pred.baseTop]])P.push(xyz(pos(h),l));
  }
  P.push(xyz(a,pred.baseTop));
  E.push({k:'side',trim:[wrap(P).map(([a,b])=>line(a,b))]});
 }
 const chain=[...exterior,...plate.flatMap(x=>x.add)];
 const H=[];
 const e=chain.pop(),start=e.a;
 let last=e.b;
 H.push(e);
 while(chain.length){
  const good=chain.map((q,i)=>[q,i]).filter(([q])=>dist(last,q.a)<=T||dist(last,q.b)<=T);
  if(good.length!==1)throw Error('rounded cap loop does not close uniquely');
  const [a,i]=good[0];
  chain.splice(i,1);last=dist(last,a.a)<=T?a.b:a.a;
  H.push(a);
 }
 if(dist(start,last)>T)throw Error('rounded cap loop is open');
 const rings=[0,pred.baseTop].map(y=>pred.circles.map(([c,r])=>ring(xyz(c,y),r)));
 E.push({k:'cap',trim:[wrap(pred.base).map(([a,b])=>line(xyz(a,0),xyz(b,0))),...rings[0].map(c=>[c])]});
 E.push({k:'cap',trim:[H,...anchor,...rings[1].map(c=>[c])]});
 for(const [i,[c,r]] of pred.circles.entries()){
  E.push({k:'hole',c,r,trim:[[rings[0][i]],[rings[1][i]]]});
 }
 return {E,rounds};
}

function edgeParts(M,e,range){
 if(!e?.curve)return null;
 const v=e.v?.map(i=>M.vertices.get(i)?.p),c=e.curve;
 let C=c;
 while(C.type==='trimmed')C=C.basis;
 if(C.type==='line'&&v?.every(Boolean))return line(...v);
 if(C.type!=='circle')return null;
 if(!v||v.every(x=>!x))return {...ring(C.c,C.r),n:C.n};
 if(!v.every(Boolean))return null;
 const P=range(C,e.sameSense,v[0],v[1],e,0);
 return {...arc(...v,C.c,C.r),n:C.n,angle:Math.abs(P.t1-P.t0)};
}

function edgeError(P,Q){
 if(P.type!==Q?.type||Boolean(P.a)!==Boolean(Q.a))return Infinity;
 let m=0;
 if(P.a)m=Math.min(Math.max(dist(P.a,Q.a),dist(P.b,Q.b)),Math.max(dist(P.a,Q.b),dist(P.b,Q.a)));
 if(P.type==='circle'){
  if(Math.abs(Math.abs(dot(Q.n,P.n??[0,1,0]))-1)>A||P.a&&Math.abs(Q.angle-Math.PI/2)>A)return Infinity;
  m=Math.max(m,dist(P.c,Q.c),Math.abs(P.r-Q.r));
 }
 return m;
}

function loopError(P,Q){
 if(P.length!==Q.length)return Infinity;
 let best=Infinity;
 for(const L of [Q,[...Q].reverse()]){
  for(let j=0;j<L.length;j++){
   let e=0;
   for(let i=0;i<P.length&&e<best;i++)e=Math.max(e,edgeError(P[i],L[(i+j)%L.length]));
   best=Math.min(e,best);
  }
 }
 return best;
}

function geometry(M,F,model,range,measure=null){
 const S=F.map(f=>[f,f.loops.map(L=>L.coedges.map(c=>edgeParts(M,M.edges.get(c.edge),range)))]);
 const used=new Set(),counts={},results=[],measurement=[],capLoops=[];
 let max=0;
 for(const P of model.E){
  const h=[];
  for(const [f,R] of S){
   if(used.has(f.id)||P.trim.length!==R.length)continue;
   let e=0;
   if(P.support){
    e=P.support(f.surface);
   }else if(P.c){
    const s=f.surface;
    if(s.type!=='cylinder'||Math.abs(Math.abs(s.a[1])-1)>A)continue;
    e=Math.max(Math.abs(P.r-s.r),dist(P.c,[s.p[0],s.p[2]]));
   }else if(f.surface.type!=='plane')continue;
   const loc=new Set();
   for(const L of P.trim){
    const q=[];
    for(const [j,N] of R.entries()){
     if(loc.has(j))continue;
     const m=loopError(L,N);
     if(m<=T)q.push([j,m]);
    }
    if(q.length!==1){e=Infinity;break;}
    const [[j,m]]=q;loc.add(j);e=Math.max(e,m);
   }
   if(e<=T)h.push([f,e,R]);
  }
  if(h.length!==1)return {failure:P.k,j:P.j,i:P.i,candidates:h.length,matched:results.length};
  const [[f,e,R]]=h;
  used.add(f.id);max=Math.max(e,max);
  counts[P.k]=(counts[P.k]??0)+1;
  if(P.k==='cap')capLoops.push(P.trim.length);
  if(P.k==='rounding'){
   results.push([P.row,P.j,P.i,f.id]);
   for(const q of R.flat())if(measure&&q.c&&dist(q.c,measure)<=T)
    measurement.push([P.row,f.id,dist(q.c,measure),q.c.every((v,i)=>Object.is(v,measure[i]))]);
  }
 }
 if(used.size!==S.length)return {failure:'body face count',expected:model.E.length,observed:S.length};
 return {faces:used.size,counts,maxMetres:max,capLoops,loops:model.E.reduce((n,p)=>n+p.trim.length,0),rows:results,measurement};
}

function earlier(M,F,model,range){
 const links=new Map();
 for(const f of F)for(const l of f.loops)for(const {edge} of l.coedges){
  if(!links.has(edge))links.set(edge,[]);
  links.get(edge).push(f);
 }
 const used=new Set(),h=[];
 let max=0;
 for(const row of model.rounds){
  const choice=[];
  for(const [edge,faces] of links){
   if(used.has(edge)||faces.length!==2||faces.some(f=>f.surface.type!=='plane'||Math.abs(f.surface.n[1])>A))continue;
   const e=edgeParts(M,M.edges.get(edge),range);
   const m=edgeError(line(row.p,row.q),e);
   if(m<=T)choice.push([edge,m]);
  }
  if(choice.length!==1)throw Error('earlier vertical edge did not match');
  const [[index,e]]=choice;
  used.add(index);max=Math.max(max,e);
  h.push([row.row,index]);
 }
 return {edges:h,maxMetres:max};
}

function main(root,maps,reader,prior){
 const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_stop_fillet.py'),root,maps,prior,'-']));
 const XT=require(p.join(reader,'src/parasolid/xt.js'));
 const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
 const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
 const {build}=require(p.join(reader,'src/brep/native.js'));
 const {range}=require(p.join(reader,'src/brep/procedural.js'));
 const target=cook(K,K.radius);
 let found=false;
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
   if(found||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
   const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
   if(h!==K.file)continue;
   found=true;
   const all=streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
   const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
   if(R.error)throw Error('bad partition framing');
   const result={};
   for(const [i,u] of R.out.entries()){
    const next=R.out[i+1];
    if(u.kind!=='partition'||next?.kind!=='deltas')continue;
    const bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
    if(parsed.error)throw Error('bad partition');
    const q=delta(Buffer.from(next.body),{bytes,parsed},XT,(g,live)=>{
     if(![7146,7147].includes(g.id))return;
     const P={...parsed,nodes:[...live.values()]};
     if(topology(P).errors.length)throw Error('native topology is open');
     const state=owner(P),M=build(P),before=g.id===7147;
     const F=M.faces.filter(f=>state.get(f.body)?.ATOM_ID_2001===122&&
                              state.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID===(before?57:472));
     if(before){result.pre=earlier(M,F,target,range);return;}
     result.post=geometry(M,F,target,range,K.measure);
     if(result.post.failure)throw Error(JSON.stringify(result.post));
     const modes=[{...K,radius:K.radius+1e-6},{...K,tip:2*K.baseTop-K.tip}];
     result.controls=modes.map(v=>Boolean(geometry(M,F,cook(v,v.radius),range).failure));
     if(result.controls.some(x=>!x))throw Error('altered radius or elevation also matches');
    });
    if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay incomplete: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
   }
   if(result.pre?.edges.length!==96||result.post?.counts.rounding!==96||result.post?.measurement.length!==1)
    throw Error('missing complete paired output');
   console.log(JSON.stringify(result));
  }
 }
 if(!found)throw Error('missing fixture');
}

if(require.main===module)main(...process.argv.slice(2).map(x=>p.resolve(x)));
module.exports={cook,owner,geometry,edgeParts,edgeError,wrap,line,arc,ring};
