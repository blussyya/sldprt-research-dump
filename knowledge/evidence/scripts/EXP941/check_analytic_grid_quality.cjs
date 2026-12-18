'use strict';

// EXP-941. Compare native bounds with previously measured angular grid counts.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
  {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const cases={
 C13_cone:[{type:'cone',observed:[48]}],C14_sphere:[{type:'sphere',observed:[68,34]}],
 C15_torus:[{type:'torus',observed:[74,40]}],C17_torus_quarter:[{type:'torus',observed:[26,55],quarter:true}]
};
const types=new Set(['Definition','CMgr','Header2','CMgrHdr2','Config-N','Config-N-ModelHeader',
 'ISolidWorksInformation','ISolidWorksInformation.xml','DLUpdateStamp','ModelStamps','Config-N-LWDATA',
 'Config-N-Properties','Config-N-Properties.xml','SwDocContentMgrInfo','DocumentSummaryInformation']);
const sources=[];
const tau=2*Math.PI;
const qCount=(r,u,eps)=>Math.max(1,Math.ceil(u/(2*Math.acos(Math.max(-1,Math.min(1,1-eps/r))))));
const deviation=(sc,A,q)=>sc*A/(6+1.6*q);
function canonical(v){return v.filter(x=>Math.abs(x)>1e-12).length===1&&Math.abs(G.norm(v)-1)<1e-12;}
for(const ver of ['SW2011','SW2022']){
 for(const [key,[prop]]of Object.entries(cases)){
  const raw=fs.readFileSync(p.join(root,'test files new',ver,key,'model.SLDPRT')),h=createHash('sha256').update(raw).digest('hex');
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const streams=P.streams(raw);
  const labels=Object.keys(streams).filter(k=>/^((Contents\/)?Config-\d+-)?Partition$/i.test(k));
  assert.equal(labels.length,1);
  const [x]=P.sections(Buffer.from(streams[labels[0]]),0).out.filter(x=>x.kind==='partition');
  const nt=XT.parse(Buffer.from(x.body),true),B=build(nt);
  const F=B.faces.filter(f=>f.surface.type===prop.type);
  assert.equal(F.length,1);
  const [f]=F,s=f.surface,a=s.a;assert(canonical(a));
  let params,diagonal,minorDiagonals;
  switch(prop.type){
   case 'sphere':
    assert(!f.loops.length&&B.faces.length===1);
    params=[[s.r,tau],[s.r,Math.PI]];
    diagonal=2*s.r*Math.sqrt(3);
    break;
   case 'cone':{
    const A=[...B.vertices.values()];
    assert.equal(A.length,1);
    const e=f.loops.flatMap(l=>l.coedges.map(c=>B.edges.get(c.edge)));
    assert.equal(e.length,1);assert.equal(e[0].curve.type,'circle');
    const r=e[0].curve.r,d=G.sub(A[0].p,e[0].curve.c),ax=Math.abs(G.dot(d,a));
    assert(G.norm(G.cross(d,a))<1e-12);
    params=[[r,tau]];
    diagonal=Math.hypot(2*r,2*r,ax);
    break;
   }
   default:{
    const edges=f.loops.flatMap(l=>l.coedges.map(c=>B.edges.get(c.edge)));
    const R=s.R+s.r;
    if(prop.quarter){
     assert.equal(edges.length,2);
     const v=edges.map(e=>G.mul(G.sub(e.curve.c,s.c),1/s.R));
     assert(v.every(canonical)&&Math.abs(G.dot(...v))<1e-12);
     diagonal=Math.hypot(R,R,2*s.r);
     params=[[R,Math.PI/2],[s.r,tau]];
    }else{
     assert(!edges.length&&B.faces.length===1);
     diagonal=Math.hypot(2*R,2*R,2*s.r);
     params=[[R,tau],[s.r,tau]];
    }
    minorDiagonals=[s.R,s.R-s.r].map(r=>[[r,params[0][1]],[s.r,tau]]);
   }
  }
  const predicted=(q,sc,limits=params)=>limits.map(([r,u])=>qCount(r,u,deviation(sc,diagonal,q)));
  const fit=(q,sc,limits=params)=>predicted(q,sc,limits).join(',')===prop.observed.join(',');
  const allowed=Array.from({length:105},(_,i)=>i+1);
  const candidates=allowed.filter(q=>fit(q,.05)),older=allowed.filter(q=>fit(q,.025));
  const intervals=(limits)=>limits.map(([r,u],i)=>{
   const n=prop.observed[i];
   return [r*(1-Math.cos(u/(2*n))),r*(1-Math.cos(u/(2*(n-1))))];
  });
  const limits=intervals(params);
  const common=[Math.max(...limits.map(x=>x[0])),Math.min(...limits.map(x=>x[1]))];
  const controls=minorDiagonals?.map(q=>{const M=intervals(q);return {intervals:M,overlap:Math.max(...M.map(x=>x[0]))<Math.min(...M.map(x=>x[1]))};});
  const scan=new Map();
  for(const l of ix.streams){
   if(!types.has(l.type)||!streams[l.name])continue;
   const B=Buffer.from(streams[l.name]);
   for(const [w,enc]of [[2,'u16'],[4,'u32'],[4,'f32'],[8,'f64']]){
    for(let i=0;i+w<=B.length;i++){
     const val=w===2?B.readUInt16LE(i):enc==='u32'?B.readUInt32LE(i):enc==='f32'?B.readFloatLE(i):B.readDoubleLE(i);
     if(candidates.includes(val))scan.set(l.type+':'+enc+':'+i,{value:val,kind:'index'});
     if(enc[0]!=='f')continue;
     for(const s of [1,1000]){
      if(common[0]<=val/s&&val/s<common[1])scan.set(l.type+':'+enc+':'+i+':'+s,{value:val,kind:'deviation'});
      if(candidates.includes(val*100))scan.set(l.type+':'+enc+':'+i+':fraction',{value:val,kind:'scaledIndex'});
     }
    }
   }
  }
  sources.push({key,file:h,code:ix.version,diagonalMetres:diagonal,observed:prop.observed,
      radiiMetres:params.map(x=>x[0]),angularSpans:params.map(x=>x[1]),intervals:limits,common,
      conflicts:controls??[],candidates,older,scan,
      prediction95:predicted(95,.05),prediction96:predicted(96,.05)});
 }
}
const meta={};
for(const c of [...new Set(sources.map(q=>q.code))]){
 const g=sources.filter(s=>s.code===c),cone=g.find(s=>s.key==='C13_cone');
 const [sphere,torus,quarter]=g.filter(x=>x!==cone);
 const Q=sphere.candidates.filter(x=>torus.candidates.includes(x));
 const old=sphere.older.filter(x=>torus.older.includes(x));
 const joint=[...sphere.scan].filter(([k])=>torus.scan.has(k)&&quarter.scan.has(k));
 const full=joint.filter(([k])=>cone.scan.has(k));
 meta[c]={sharedGridIndex:Q,olderSharedGridIndex:old,
     quarterHolds:Q.filter(q=>quarter.candidates.includes(q)),coneHolds:Q.filter(q=>cone.candidates.includes(q)),
     jointOffsets:joint.map(([k,v])=>[k,v.value,torus.scan.get(k).value,quarter.scan.get(k).value]),
     jointWithCone:full.map(([k])=>[k,cone.scan.get(k).value]),
     distinctHits:g.map(o=>[o.key,o.scan.size])};
}
console.log(JSON.stringify({sources:sources.map(({scan,...r})=>r),meta},null,2));
