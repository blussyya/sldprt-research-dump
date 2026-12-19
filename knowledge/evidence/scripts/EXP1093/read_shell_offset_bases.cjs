'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(x=>p.resolve(x));
const scripts=p.resolve(__dirname,'..');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},todo=new Map(),out=[];
const T=1e-9;
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(!r.literal||r.values.length!==1||r.values[0][1]!=='D1')continue;
 if(!todo.has(r.file))todo.set(r.file,new Map());
 const B=todo.get(r.file);
 if(!B.has(r.stream))B.set(r.stream,[]);
 B.get(r.stream).push(r);
}
const mapsToLook=new Set(['FACE_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ATOM_ID_2001']);
function splineBasis(M,surface){
 if(surface?.name!=='B_SURFACE')return null;
 const n=M.get(surface.values.nurbs)?.values;
 if(!n)return null;
 const shape=['u_degree','v_degree','n_u_vertices','n_v_vertices','vertex_dim','rational','u_periodic','v_periodic','u_closed','v_closed'];
 const fields=[[n.bspline_vertices,'vertices'],[n.u_knot_mult,'mult'],[n.v_knot_mult,'mult'],
               [n.u_knots,'knots'],[n.v_knots,'knots']].map(([i,k])=>M.get(i)?.values[k]);
 if(fields.some(f=>!f||!Array.from(f).every(Number.isFinite)))return null;
 const chars=JSON.stringify([shape.map(k=>n[k]??null),...fields],(k,x)=>Object.is(x,-0)?'-0':x);
 return createHash('sha256').update(chars).digest('hex');
}
function splineGeometry(M,surface){
 const n=M.get(surface?.values.nurbs)?.values;
 if(surface?.name!=='B_SURFACE'||!n)return null;
 const arr=(k,z)=>M.get(n[k])?.values[z];
 const ctrl=[],weights=n.rational?[]:null,values=arr('bspline_vertices','vertices');
 const knots=(mk,kk)=>{
  const m=arr(mk,'mult'),q=arr(kk,'knots'),r=[];
  if(!m||!q)return null;
  for(let i=0;i<m.length;i++)for(let j=0;j<m[i];j++)r.push(q[i]);
  return r;
 };
 if(!values)return null;
 for(let i=0;i<n.n_u_vertices;i++){
  const row=[],wts=[];ctrl.push(row);if(weights)weights.push(wts);
  for(let j=0;j<n.n_v_vertices;j++){
   const off=(i*n.n_v_vertices+j)*n.vertex_dim,w=n.rational?values[off+n.vertex_dim-1]:1;
   if(!w)return null;
   row.push([values[off]/w,values[off+1]/w,values[off+2]/w]);wts.push(w);
  }
 }
 const ku=knots('u_knot_mult','u_knots'),kv=knots('v_knot_mult','v_knots');
 if(!ku||!kv)return null;
 return {type:'bspline',du:n.u_degree,dv:n.v_degree,ctrl,weights,ku,kv,uPeriodic:!!n.u_periodic,
         vPeriodic:!!n.v_periodic,uClosed:!!n.u_closed,vClosed:!!n.v_closed,sense:surface.values.sense==='-'?-1:1};
}
const evalRange=(r,t)=>r[0]+(r[1]-r[0])*t;
function compareSampledSpline(a,b){
 const S=a.basisGeom,T0=b.basisGeom;
 if(!S||!T0)return null;
 const R=G.surfaceRange(S),R2=G.surfaceRange(T0),report={mapped:[],spatial:[]};
 const fractions=Array.from({length:7},(_,i)=>(i+0.5)/7);
 const source=(x,y)=>G.surfaceEval(S,evalRange(R[0],x),evalRange(R[1],y));
 const comparison=(x,y)=>G.surfaceEval(T0,evalRange(R2[0],x),evalRange(R2[1],y));
 for(const swap of [false,true])for(const f of [false,true])for(const g of [false,true]){
  let err=0;
  for(const x of fractions)for(const y of fractions){
   const aa=source(x,y),u=f?1-x:x,v=g?1-y:y,bb=swap?comparison(v,u):comparison(u,v);
   err=Math.max(err,G.dist(aa.p,bb.p));
  }
  report.mapped.push({swap,f,g,err});
 }
 let maximum=0,reverse=0,offsetError=0,control=Infinity,chartWorst=0,projectParamMaxU=0,projectParamMaxV=0;
 for(const x of fractions)for(const y of fractions){
  const Ta=comparison(x,y),Sa=source(x,y),u=evalRange(R2[0],x),v=evalRange(R2[1],y);
  const seed0={u:evalRange(R[0],x),v:evalRange(R[1],y)};
  const A=G.surfaceFoot(S,Ta.p,seed0),B=G.surfaceFoot(T0,Sa.p,{u,v});
  maximum=Math.max(maximum,G.dist(A.q,Ta.p));
  chartWorst=Math.max(chartWorst,G.dist(Ta.p,G.surfaceEval(S,u,v).p));
  projectParamMaxU=Math.max(projectParamMaxU,Math.abs(A.u-u));
  projectParamMaxV=Math.max(projectParamMaxV,Math.abs(A.v-v));
  reverse=Math.max(reverse,G.dist(B.q,Sa.p));
  const expected=G.add(A.q,G.mul(A.n,-a.outward*b.queryRead));
  const actual=G.surfaceEval({type:'offset',basis:T0,d:b.native.offset},u,v).p;
  offsetError=Math.max(offsetError,G.dist(expected,actual));
  control=Math.min(control,G.dist(G.add(A.q,G.mul(A.n,a.outward*b.queryRead)),actual));
 }
 report.spatial={forward:maximum,reverse,offsetError,flippedSideMinimum:control};
 report.chartInput={before:[S.du,S.dv,S.ctrl.length,S.ctrl[0].length],after:[T0.du,T0.dv,T0.ctrl.length,T0.ctrl[0].length]};
 report.basisControls={old:S,replacement:T0};
 report.sharedChart={withinOld:R.every(([lo,hi],i)=>R2[i][0]>=lo-1e-12&&R2[i][1]<=hi+1e-12),
  boundsMatch:R.every(([lo,hi],i)=>Object.is(lo,R2[i][0])&&Object.is(hi,R2[i][1])),
  chartWorst,projectParamMaxU,projectParamMaxV,degreeMatch:S.du===T0.du&&S.dv===T0.dv};
 return report;
}

function state(nodes,st){
 const M=new Map(nodes.map(x=>[x.index,x])),attrs=new Map(),names=new Map(),S=[];
 for(const n of M.values()){
  if(n.type!==81)continue;
  const key=M.get(M.get(n.values.definition)?.values.identifier)?.values.string;
  if(!mapsToLook.has(key))continue;
  const owner=M.get(n.values.owner);
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(!v.length)continue;
  if(key==='FACE_ID_2001'&&owner?.type===14&&v.length>=5){
   const surf=M.get(owner.values.surface),body=M.get(owner.values.shell||owner.values.front_shell)?.values.body;
   if(!surf||!body)continue;
   const f={id:owner.values.node_id??owner.index,ptr:owner.index,body,shape:surf.name,native:surf.values,
            outward:surf.values.sense===owner.values.sense?1:-1,v};
   if(surf.name==='B_SURFACE'){f.checkBasis=splineBasis(M,surf);f.basisGeom=splineGeometry(M,surf);}
   if(surf.name==='OFFSET_SURF'){
    const H=M.get(surf.values.surface);f.checkBasis=splineBasis(M,H);f.basisGeom=splineGeometry(M,H);f.basisSense=H?.values.sense==='-'?-1:1;
   }
   const prefix=v.slice(0,5).join(',');
   if(!names.has(prefix))names.set(prefix,[]);
   names.get(prefix).push(f);
   if(v[0]===65&&v.length>=9)S.push(f);
  }else if(owner?.type===12&&v.length===1){
   if(!attrs.has(owner.index))attrs.set(owner.index,{});
   attrs.get(owner.index)[key]=v[0];
  }
 }
 return {st,names,S,attrs};
}
function compare(a,b){
 if(a.shape==='B_SURFACE'&&b.shape==='OFFSET_SURF'){
  if(!a.checkBasis||a.checkBasis!==b.checkBasis)return null;
  return {d:b.native.offset*b.basisSense*a.outward,opposed:a.outward!==b.outward,exactBasis:true};
 }
 if(a.shape!==b.shape)return null;
 const s=a.native,q=b.native,parallel=(u,v)=>Math.min(G.norm(G.cross(G.unit(u),G.unit(v))),
                                                         G.norm(G.cross(G.unit(u),G.mul(G.unit(v),-1))))<=1e-10;
 const sign=(u,v)=>G.dot(G.unit(u),G.unit(v))<0?-1:1;
 if(a.shape==='PLANE'){
  if(!parallel(s.normal,q.normal))return null;
  const d=G.dot(G.sub(q.pvec,s.pvec),G.unit(s.normal))*a.outward;
  return {d,opposed:a.outward*sign(s.normal,q.normal)*b.outward===-1};
 }
 if(a.shape==='CYLINDER'||a.shape==='CONE'){
  if(!parallel(s.axis,q.axis))return null;
  const w=G.sub(q.pvec,s.pvec),z=G.dot(w,G.unit(s.axis));
  if(G.norm(G.sub(w,G.mul(G.unit(s.axis),z)))>T)return null;
  if(a.shape==='CYLINDER')return {d:(q.radius-s.radius)*a.outward,opposed:a.outward!==b.outward};
  if(sign(s.axis,q.axis)!==1||Math.abs(s.sin_half_angle-q.sin_half_angle)>1e-10||
     Math.abs(s.cos_half_angle-q.cos_half_angle)>1e-10)return null;
  const d=(q.radius-s.radius)*s.cos_half_angle-z*s.sin_half_angle;
  return {d:d*a.outward,opposed:a.outward!==b.outward};
 }
 if(a.shape==='SPHERE'&&G.dist(s.centre,q.centre)<=T)
  return {d:(q.radius-s.radius)*a.outward,opposed:a.outward!==b.outward};
 if(a.shape==='TORUS'&&G.dist(s.centre,q.centre)<=T&&parallel(s.axis,q.axis)&&Math.abs(s.major_radius-q.major_radius)<=T)
  return {d:(q.minor_radius-s.minor_radius)*a.outward,opposed:a.outward!==b.outward};
 return null;
}
function verify(query,stacks){
 const r={file:query.file,stream:query.stream,code:query.code,feature:query.id,offset:query.values[0][0],countedStates:0,
          bodyStates:0,pairs:[],noPredecessor:0,unjoined:[]};
 const d=Math.abs(query.values[0][2]);
 for(const V of stacks){
  for(const [i,after]of V.entries()){
   const shell=after.S.filter(f=>f.v[1]===query.id&&after.attrs.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID===query.id);
   r.countedStates++;
   if(!shell.length)continue;
   r.bodyStates++;
   for(const f of shell){
    const key=f.v.slice(4,9).join(',');
    const choices=[],beforeTypes=new Set(),candidateSplines=[];
    let anySeed=false;
    for(let j=i+1;j<V.length;j++){
     const pre=V[j],other=pre.names.get(key)??[];
     for(const g of other){
      const prop=pre.attrs.get(g.body);
      if(prop?.LAST_BODY_MODIFYING_FEATURE_ID===query.id)continue;
      anySeed=true;beforeTypes.add(g.shape);
      const ret=compare(g,f);
      if(!ret){
       if(f.shape==='OFFSET_SURF'&&g.shape==='B_SURFACE'&&f.basisGeom&&g.basisGeom)
        candidateSplines.push({pre:pre.st,j,g});
       continue;
      }
      const sameBody=prop?.ATOM_ID_2001!==undefined&&prop.ATOM_ID_2001===after.attrs.get(f.body)?.ATOM_ID_2001;
      const diff=Math.abs(Math.abs(ret.d)-d);
      choices.push({snapshot:pre.st,age:j-i,face:g.id,ret,sameBody,diff});
     }
    }
    if(!choices.length){
      r.noPredecessor++;
      f.queryRead=d;
      const near=Math.min(...candidateSplines.map(x=>x.j));
      const spatial=candidateSplines.filter(v=>v.j===near).map(p=>({source:p.g.id,state:p.pre,
          absStoredResidual:Math.abs(Math.abs(f.native.offset)-d),sampled:compareSampledSpline(p.g,f)}));
      r.unjoined.push({snapshot:after.st,face:f.id,shape:f.shape,nativeBaseType:f.v[4],anySeed,beforeTypes:[...beforeTypes].sort(),spatial});
      continue;
    }
    const nearest=Math.min(...choices.map(q=>q.age)),closest=choices.filter(q=>q.age===nearest);
    const based=closest.some(x=>x.sameBody)?closest.filter(x=>x.sameBody):closest;
    const q=based.map(x=>({snapshot:x.snapshot,age:x.age,face:x.face,sameBody:x.sameBody,
                           residual:x.diff,match:x.diff<=T,exactBasis:x.ret.exactBasis??null,opposed:x.ret.opposed,signedSide:Math.sign(x.ret.d),
                           shiftedMatches:Math.abs(Math.abs(x.ret.d)-(d+1e-6))<=T,
                           quotientMatches:Math.abs(Math.abs(x.ret.d)-2*d)<=T}));
    r.pairs.push({snapshot:after.st,face:f.id,shape:f.shape,nativeBaseType:f.v[4],closest:q});
   }
  }
 }
 return r;
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(!todo.has(key))continue;
 const W=todo.get(key);todo.delete(key);
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,key+'.json.gz')))),all=P.streams(raw,codec);
 for(const [id,queries]of W){
  const stream=ix.streams.find(s=>s.id===id),scope=all[stream.name.replace(/-ResolvedFeatures$/,'-Partition')];
  const stages=[],SS=scope?P.sections(scope,0,codec).out:[];
  for(const [j,rec]of SS.entries()){
   if(rec.kind!=='partition')continue;
   const bytes=Buffer.from(rec.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   const one=[state(parsed.nodes,[j,null])];
   if(SS[j+1]?.kind==='deltas')delta(Buffer.from(SS[j+1].body),{bytes,parsed},XT,(stage,live)=>{
    if(stage.header[4]===0)one.push(state([...live.values()],[j,stage.id]));
   });
   stages.push(one);
  }
  for(const q of queries)out.push(verify(q,stages));
 }
}
if(todo.size)throw Error('fixture not matched');
out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.offset-b.offset);
console.log(JSON.stringify(out.filter(r=>r.unjoined.length),null,1));
