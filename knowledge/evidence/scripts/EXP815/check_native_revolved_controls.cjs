'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const T=1e-9,A=1e-10;
const sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,v)=>a.map(x=>x*v),dist=(a,b)=>Math.hypot(...sub(a,b));
const add=(a,b)=>a.map((x,i)=>x+b[i]),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=v=>mul(v,1/Math.hypot(...v));

function rotate(v,a,t){
 return add(add(mul(v,Math.cos(t)),mul(cross(a,v),Math.sin(t))),mul(a,dot(v,a)*(1-Math.cos(t))));
}

function wholeCircle(M,L){
 if(L.coedges.length!==1)return null;
 const [{edge}]=L.coedges,e=M.edges.get(edge);
 const C=e?.curve;
 if(C?.type!=='circle'||e.v?.some(Boolean))return null;
 return {edge,c:C.c,n:C.n,r:C.r};
}

function circleError(M,L,c,n,r){
 const E=wholeCircle(M,L);
 if(!E||Math.abs(Math.abs(dot(E.n,n))-1)>A)return null;
 const e=Math.max(dist(E.c,c),Math.abs(E.r-r));
 return e<=T?[E.edge,e]:null;
}

function compare(M,F,Q,D,flip=false){
 const f=F.filter(x=>x.surface.type===Q.kind);
 if(f.length!==1)return null;
 const [g]=f,S=g.surface;
 if(Math.abs(Math.abs(dot(Q.axis,S.a))-1)>A)return null;
 if(Q.kind==='cone'){
  if(F.length!==2||g.loops.length!==2||dot(Q.axis,S.a)<1-A||Math.abs(S.angle-Q.halfAngle)>A)return null;
  const old=[...g.loops].find(L=>L.vertex&&!L.coedges.length),circ=[...g.loops].find(L=>L.coedges.length);
  if(!old||!circ)return null;
  const V=M.vertices.get(old.vertex);
  if(!V)return null;
  const apex=sub(S.p,mul(S.a,S.r/Math.tan(S.angle)));
  const cap=F.filter(f=>f.surface.type==='plane'&&f.loops.length===1);
  if(cap.length!==1)return null;
  const r=circleError(M,circ,Q.mouth,Q.axis,Q.minor);
  const r2=circleError(M,cap[0].loops[0],Q.mouth,Q.axis,Q.minor);
  if(!r||!r2||r[0]!==r2[0])return null;
  const e=Math.max(dist(apex,Q.apex),dist(V.p,Q.apex),r[1],r2[1]);
  return e<=T?{faces:2,loops:3,maxMetres:e,round:g.id,terminals:[r[0]],tips:[old.vertex]}:null;
 }
 let e=Math.max(dist(S.c,Q.centre),Math.abs(S.r-Q.minor));
 if(Q.kind==='torus')e=Math.max(e,Math.abs(S.R-Q.major));
 if(e>T)return null;
 if(!D.partial)return F.length===1&&!g.loops.length?
    {faces:1,loops:0,maxMetres:e,round:g.id,terminals:[],tips:[]}:null;
 if(Q.kind!=='torus'||F.length!==3||g.loops.length!==2)return null;
 const alpha=D.angle[1]*(flip?-1:1);
 const v0=sub(Q.profileCentre,Q.centre),v1=rotate(v0,Q.axis,alpha);
 const c0=Q.profileCentre,c1=add(v1,Q.centre);
 const n0=unit(cross(Q.axis,v0)),n1=unit(cross(Q.axis,v1));
 const hits=[];
 const measured=[];
 const planes=F.filter(f=>f.surface.type==='plane'&&f.loops.length===1);
 for(const [c,n] of [[c0,n0],[c1,n1]]){
  const found=g.loops.map(L=>circleError(M,L,c,n,Q.minor)).filter(Boolean);
  const plane=planes.filter(f=>Math.abs(Math.abs(dot(f.surface.n,n))-1)<=A&&Math.abs(dot(sub(c,f.surface.p),n))<=T);
  if(found.length!==1||plane.length!==1)return null;
  const [[k,x]]=found,r=circleError(M,plane[0].loops[0],c,n,Q.minor);
  if(!r||r[0]!==k)return null;
  hits.push(k);measured.push(wholeCircle(M,plane[0].loops[0]).c);
  e=Math.max(e,x,r[1]);
 }
 if(hits[0]===hits[1])return null;
 const [start,end]=measured.map(c=>sub(c,Q.centre));
 const theta=Math.atan2(dot(cross(start,end),Q.axis),dot(start,end));
 if(Math.abs(theta-alpha)>A)return null;
 return {faces:3,loops:4,maxMetres:e,round:g.id,terminals:hits,tips:[],measuredSweepRad:theta};
}

function translated(Q){
 const S={...Q};
 for(const k of ['apex','mouth','centre','profileCentre']){
  if(k in S)S[k]=add(S[k],[1e-6,0,0]);
 }
 return S;
}

function main(root,maps,reader){
 const rows=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_revolved_controls.py'),root,maps,'-']));
 const data=new Map(rows.map(row=>[row[0].file,row]));
 const XT=require(p.join(reader,'src/parasolid/xt.js'));
 const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
 const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
 const {build}=require(p.join(reader,'src/brep/native.js'));
 const ret=[];
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
   if(!data.size||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
   const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
   if(!data.has(h))continue;
   const [D,Q]=data.get(h);
   data.delete(h);
   const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
   const all=streams(raw),n=map.streams[D.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
   const section=sections(all[n],0);
   if(section.error)throw Error('bad native framing');
   const U=section.out.find(x=>x.kind==='partition');
   const P=XT.parse(U.body,true);
   if(P.error||topology(P).errors.length)throw Error('native body is not closed');
   const M=build(P),O=owner(P);
   const F=M.faces.filter(f=>O.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID===D.feature&&O.get(f.body)?.ATOM_ID_2001);
   const H=compare(M,F,Q,D);
   if(!H)throw Error('missing unique complete match for '+h.slice(0,8));
   const mis=compare(M,F,translated(Q),D);
   const opp=compare(M,F,Q,D,true);
   if(mis||Boolean(opp)===Boolean(D.partial))throw Error('non-discriminating control');
   ret.push({file:h.slice(0,8),save:D.save,stream:D.stream,feature:D.feature,
             kind:Q.kind,...H,shiftRejected:true,oppositeSweepRejected:D.partial});
  }
 }
 if(data.size)throw Error('missing control fixture');
 console.log(JSON.stringify(ret));
}

if(require.main===module)main(...process.argv.slice(2).map(x=>p.resolve(x)));
