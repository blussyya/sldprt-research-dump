'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report,prior]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),G=require(reader+'/src/geom/eval'),XT=require(reader+'/src/parasolid/xt'),{build}=require(reader+'/src/brep/native');
const {delta}=require(process.env.SCRIPTS+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},W=new Map(),out=[];
const bad=new Set(JSON.parse(fs.readFileSync(prior)).filter(x=>x.faces&&(x.centroidResidual>1e-9||x.volumeRelative>1e-9||x.areaRelative>1e-9)).map(q=>[q.file,q.config,q.at].join(':')));
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(!bad.has([r.file,r.config,r.at].join(':')))continue;
 if(!W.has(r.file))W.set(r.file,[]);
 W.get(r.file).push(r);
}
const zero=[0,0,0],add=G.add,sub=G.sub,scale=G.mul,dot=G.dot,cross=G.cross;
function getLoop(f,m){
 const out=[];
 for(const loop of f.loops){
  const e=loop.coedges.map(q=>{
   const v=m.edges.get(q.edge);
   if(!v?.v||v.curve.type!=='line')return null;
   return q.sense?v.v:[v.v[1],v.v[0]];
  });
  if(!e.length||e.some((x,i)=>!x||x[1]!==e[(i+1)%e.length]?.[0]))return null;
  out.push(e.map(([i])=>m.vertices.get(i).p));
 }
 return out;
}
function analyticProps(m){
 if(!m.faces.length)return null;
 const O=m.faces.map(f=>f.surface.p).find(v=>v?.length===3)??zero;
 const V0=()=>[0,0,0],M0=()=>Array.from({length:3},V0),subO=x=>sub(x,O),T=1e-9,A=1e-10;
 let v=0,area=0,first=V0(),second=M0();
 const refs=new Map(),surfaceCounts={};
 const dotSelf=(x,y)=>x.map(a=>y.map(b=>a*b));
 function push(darea,xn,c,Q){
  area+=darea;v+=xn*darea/3;first=add(first,scale(c,xn/4));
  for(let i=0;i<3;i++)for(let j=0;j<3;j++)second[i][j]+=Q[i][j]*xn/5;
 }
 function circleRing(L){
  if(L.coedges.length!==1)return null;
  const fin=L.coedges[0],e=m.edges.get(fin.edge);
  if(e?.curve.type!=='circle'||e.v&&e.v[0]!==e.v[1])return null;
  return {...e.curve,sign:(fin.sense===e.sameSense?1:-1)};
 }
 function facePlane(f){
  const s=f.surface,n=scale(s.n,f.sameSense?1:-1),xn=dot(n,subO(s.p));
  const outer=[];
  for(const L of f.loops){
   const ring=circleRing(L);
   if(ring){
    if(Math.abs(Math.abs(dot(n,ring.n))-1)>A||Math.abs(dot(n,sub(ring.c,s.p)))>T)return false;
    const a=ring.sign*Math.sign(dot(n,ring.n))*Math.PI*ring.r*ring.r,c=subO(ring.c);
    const H=M0();
    for(let i=0;i<3;i++)for(let j=0;j<3;j++)H[i][j]=a*(c[i]*c[j]+ring.r*ring.r/4*((i===j?1:0)-n[i]*n[j]));
    outer.push({a,M:scale(c,a),H});
    continue;
   }
   const loops=getLoop({...f,loops:[L]},m);
   if(!loops?.length)return false;
   const X=loops[0].map(subO),S={a:0,M:V0(),H:M0()};
   for(let j=1;j+1<X.length;j++){
    const [a,b,c]=[X[0],X[j],X[j+1]],d=add(add(a,b),c),area=dot(n,cross(sub(b,a),sub(c,a)))/2;
    S.a+=area;S.M=add(S.M,scale(d,area/3));
    for(let i=0;i<3;i++)for(let k=0;k<3;k++)S.H[i][k]+=area*(d[i]*d[k]+a[i]*a[k]+b[i]*b[k]+c[i]*c[k])/12;
   }
   outer.push(S);
  }
  if(!outer.length)return false;
  const major=outer.reduce((a,b)=>Math.abs(b.a)>Math.abs(a.a)?b:a);
  const sign=Math.sign(major.a);
  if(!sign||outer.some(q=>q!==major&&q.a*sign>=0))return false;
  for(const {a,M,H} of outer)push(a*sign,xn,scale(M,sign),H.map(x=>scale(x,sign)));
  return true;
 }
 function faceBand(f){
  const s=f.surface;
  if(f.loops.length!==2)return false;
  const L=f.loops.map(circleRing);
  if(L.some(x=>!x))return false;
  const A0=G.unit(s.a),level=x=>dot(sub(x.c,s.p),A0);
  L.sort((a,b)=>level(a)-level(b));
  if(L.some(x=>{
   const d=sub(x.c,s.p);
   return G.norm(sub(d,scale(A0,dot(d,A0))))>T||Math.abs(Math.abs(dot(A0,x.n))-1)>A;
  }))return false;
  const [a,b]=L,C=subO(a.c),h=level(b)-level(a),slope=(b.r-a.r)/h;
  if(h<=T||Math.min(a.r,b.r)<=T)return false;
  if(s.type==='cylinder'){
   if(Math.max(Math.abs(a.r-s.r),Math.abs(b.r-s.r))>T)return false;
  }else if(Math.abs(Math.abs(slope)-Math.abs(Math.tan(s.angle)))>A)return false;
  const U=G.unit(s.x),V=G.unit(cross(A0,U)),sign=f.sameSense?1:-1;
  const nodes=[[0,8/9],[-Math.sqrt(3/5),5/9],[Math.sqrt(3/5),5/9]];
  for(const [g,w]of nodes){
   const t=h*(1+g)/2,r=a.r+slope*t;
   for(let k=0;k<16;k++){
    const t0=(2*Math.PI)*k/16,R=add(scale(U,Math.cos(t0)),scale(V,Math.sin(t0)));
    const point=add(add(C,scale(A0,t)),scale(R,r));
    const normal=scale(sub(R,scale(A0,slope)),sign/Math.hypot(1,slope));
    const da=(2*Math.PI/16)*r*Math.hypot(1,slope)*h*w/2,xn=dot(point,normal);
    push(da,xn,scale(point,da),dotSelf(point,point).map(q=>scale(q,da)));
   }
  }
  return true;
 }
 for(const f of m.faces){
  for(const loop of f.loops)for(const fin of loop.coedges)refs.set(fin.edge,(refs.get(fin.edge)??0)+1);
  const t=f.surface.type;
  if(!(t==='plane'?facePlane(f):t==='cylinder'||t==='cone'?faceBand(f):false))return null;
  surfaceCounts[t]=(surfaceCounts[t]??0)+1;
 }
 if([...refs.values()].some(n=>n!==2)||v<=0||area<=0)return null;
 const C=scale(first,1/v),I=second.map((row,i)=>row.map((y,j)=>y-v*C[i]*C[j]));
 const tr=I[0][0]+I[1][1]+I[2][2];
 return {volume:v,area,centroid:add(C,O),inertia:I.map((a,i)=>a.map((v,j)=>(i===j?tr:0)-v)),faces:m.faces.length,surfaceCounts,bodies:m.bodies.length};
}
function comparison(P0,words){
 const [x,y,z,V,A,M]=words;
 const C=G.dist(P0.centroid,[x,y,z]),volumeRel=Math.abs(P0.volume-V)/P0.volume,areaRel=Math.abs(P0.area-A)/P0.area;
 const positions=[[0,0],[1,1],[2,2],[0,1],[0,2],[1,2]];
 const norm=Math.max(...P0.inertia.flat().map(Math.abs))/P0.volume;
 const tensorError=Math.max(...positions.map(([i,j],k)=>Math.abs(words[6+k]/M-P0.inertia[i][j]/P0.volume)))/norm;
 return {centroid:C,volumeRel,areaRel,tensorError,
         pass:C<=1e-9&&volumeRel<=1e-9&&areaRel<=1e-9&&tensorError<=1e-8};
}
function core(b,a){
 if(a<0||a+248>b.length)return null;
 for(let i=0;i<9;i++)if(b.readDoubleLE(a+176+8*i)!==(i%4===0?1:0))return null;
 const values=Array.from({length:12},(_,i)=>b.readDoubleLE(a+8*i));
 return values.every(Number.isFinite)&&Math.min(...values.slice(3,6))>0?values:null;
}
function alternative(b){
 const name='moPrtExplViewManager_c',M=Buffer.concat([Buffer.from([255,255,1,0,name.length,0]),Buffer.from(name)]);
 const all=[];
 for(let i=b.indexOf(M);i>=0;i=b.indexOf(M,i+1))for(let d=255;d<=266;d++){
  const v=core(b,i-d);
  if(v)all.push({at:i-d,values:v});
 }
 return all;
}
for(const path of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(path)||path.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,path)),hash=createHash('sha256').update(bytes).digest('hex');
 if(!W.has(hash))continue;
 const cases=W.get(hash);W.delete(hash);
 const all=P.streams(bytes,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
 const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 for(const q of cases){
  const key=ix.streams.find(x=>x.id===q.stream).name,B=Buffer.from(all[key]),a=q.at;

  const unknown=Array.from({length:Math.floor((q.end-a)/8)},(_,i)=>B.readDoubleLE(a+8*i));
  const part=Object.keys(native).find(k=>new RegExp('(?:^|/)Config-'+q.config+'-Partition$','i').test(k));
  const base={file:hash,code:q.code,config:q.config,at:a,n:q.end-a,copy:q.copyAt>=0};
  if(!part){out.push({...base,error:'configuration partition absent'});continue;}
  const cfgName=Object.keys(native).find(k=>new RegExp('(?:^|/)Config-'+q.config+'$','i').test(k));
  const alternatives=cfgName?alternative(Buffer.from(native[cfgName])):[];
  let states=0,complete=0,errors=0;
  const matches=[],altMatches=[];
  function check(parsed,state){
   states++;
   let prop;
   try{prop=analyticProps(build(parsed));}catch(e){errors++;return;}
   if(!prop)return;
   complete++;
   const A=comparison(prop,unknown);
   if(A.pass)matches.push({state,comparison:A});
   for(const candidate of alternatives){
    const v=comparison(prop,candidate.values);
    if(v.pass)altMatches.push({state,at:candidate.at,comparison:v});
   }
  }
  const head=P.assemble(native,part,codec,{}).parsed;
  check(head,'head');
  const sections=P.sections(native[part],0,codec).out;
  for(const [j,t]of sections.entries()){
   if(t.kind!=='partition')continue;
   const bytes=Buffer.from(t.body),parsed=XT.parse(bytes,true);
   if(parsed.error){errors++;continue;}
   check(parsed,[j,null]);
   const next=sections[j+1];
   if(next?.kind==='deltas')delta(Buffer.from(next.body),{bytes,parsed},XT,(g,live)=>check({...parsed,nodes:[...live.values()]},[j,g.id]));
  }
  out.push({...base,states,complete,errors,alternateAt:alternatives.map(x=>x.at),cmgrMatches:matches,configMatches:altMatches});
 }
}
if(W.size)throw Error('missing input fixtures');
console.log(JSON.stringify(out,null,1));
