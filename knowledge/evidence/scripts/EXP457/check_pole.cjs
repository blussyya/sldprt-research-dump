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
  const [f]=exact,poles=[],N=new Set(),B=new Set();
  for(let i=0;i<f.vertexCount;i++){
   const p=Array.from(f.vertices.slice(3*i,3*i+3));
   if(d(p,pole)<bar){
    poles.push(i);N.add(Array.from(f.normals.slice(3*i,3*i+3)).join(','));B.add(p.join(','));
   }
  }
  const nearest=Math.max(...poles.map(i=>d(Array.from(f.vertices.slice(3*i,3*i+3)),pole)));
  const seen=new Set(poles);let triangles=0;
  const Y=G.cross(s.a,s.x),phi=-Math.acos(-s.R/s.r),r=Math.cos(phi),z=Math.sin(phi);
  const metrics={start:[],end:[],mid:[],midAnalytic:[],flat:[],axial:[],lowSide:[],highSide:[],chooseLower:[],sameSense:[],axisBits:[]};
  let exactBits=0;
  const D=TAU/72,key=v=>v.map(Math.fround).join(',');
  const vf=i=>Array.from(f.vertices.slice(3*i,3*i+3));
  const nf=i=>Array.from(f.normals.slice(3*i,3*i+3));
  const min=(q,e)=>Math.min(d(q,e),d(q,e.map(x=>-x)));
  const wrap=x=>x-TAU*Math.round(x/TAU);
  const param=p=>inverseBranches(s,p)[0][2];
  for(let k=0;k<f.triangleIndices.length;k+=3){
   const row=Array.from(f.triangleIndices.slice(k,k+3)),pp=row.find(q=>seen.has(q));
   if(pp===undefined)continue;
   triangles++;
   const n=nf(pp),ids=row.filter(i=>i!==pp),A=vf(ids[0]),B=vf(ids[1]);
   const t=param(A),w=param(B),step=wrap(w.u-t.u),mid=t.u+step/2;
   const expect=(q,v=phi)=>G.add(G.mul(G.add(G.mul(s.x,Math.cos(q)),G.mul(Y,Math.sin(q))),Math.cos(v)),G.mul(s.a,Math.sin(v)));
   metrics.start.push(min(n,expect(t.u)));metrics.end.push(min(n,expect(w.u)));metrics.mid.push(min(n,expect(mid)));
   metrics.midAnalytic.push(min(n,expect(mid,(t.v+w.v)/2)));
   metrics.flat.push(min(n,G.unit(G.cross(sub(A,pole),sub(B,pole)))));
   const az=step>=0?t.u:w.u,lower=expect(az),grid=expect(Math.round(az/D)*D);
   metrics.chooseLower.push(min(n,lower));
   metrics.sameSense.push(G.dot(n,lower));
   metrics.axisBits.push(min(n,grid));
   exactBits+=key(grid)===key(n);
   metrics.axial.push(Math.abs(Math.abs(G.dot(n,s.a))-Math.abs(z)));
   metrics.lowSide.push(Math.min(step,0));
   metrics.highSide.push(Math.max(step,0));
  }
  const summary=Object.fromEntries(Object.entries(metrics).map(([k,v])=>[k,[Math.min(...v),Math.max(...v),v.filter(x=>x<=1e-7).length]]));
  const inverse=G.surfaceEval(s,0,phi).p;
  const ring=face.loops.find(l=>l.coedges.length);
  const curve=m.edges.get(ring.coedges[0].edge).curve;
  const end=G.curvePoint(curve,0),rimV=inverseBranches(s,end)[0][2].v;
  const steps=5,delta=(rimV-phi)/steps;
  const choice=(v)=>v-TAU*Math.floor(v/TAU);
  const Q=v=>Array.from(v).map(Math.fround).join(',');
  const unique=new Set(),R=Array.from({length:steps-1},()=>({points:0,exact:0,max:0}));
  const boundary={points:0,grid74:0,grid74Exact:0,grid72:0,orthExact:0,orthMax:0,linearMax:0,radialMax:0};
  const evalR=u=>G.surfaceEval(s,u,rimV).p;
  const dot=G.dot;
  for(let i=0;i<f.vertexCount;i++){
   if(seen.has(i))continue;
   const p=vf(i),bits=Q(p);
   if(unique.has(bits))continue;
   unique.add(bits);
   const [, ,q]=inverseBranches(s,p)[0],u=choice(q.u),j=Math.round((q.v-phi)/delta);
   const k=Math.round(u/D),u72=k*D;
   if(j>=1&&j<steps){
    const v=G.surfaceEval(s,u72,phi+j*delta).p,r=R[j-1];
    r.points++;r.exact+=Q(v)===bits;r.max=Math.max(r.max,d(v,p));
   }else if(j===steps){
    boundary.points++;
    const h=TAU/74;
    if(Math.abs(u-u72)>1e-3){
     boundary.grid74++;boundary.grid74Exact+=Q(evalR(h*Math.round(u/h)))===bits;
    }else{
     const U0=Math.floor(u72/h)*h,U1=U0+h,E=evalR(u72),a=evalR(U0),b=evalR(U1),v=G.sub(b,a);
     const project=G.add(a,G.mul(v,dot(sub(E,a),v)/dot(v,v)));
     const linear=G.add(a,G.mul(v,(u72-U0)/h));
     const axis=G.add(G.mul(s.x,Math.cos(u72)),G.mul(Y,Math.sin(u72)));
     const at=(U0+U1)/2,midDir=G.add(G.mul(s.x,Math.cos(at)),G.mul(Y,Math.sin(at)));
     const radial=G.add(E,G.mul(axis,dot(sub(a,E),midDir)/dot(axis,midDir)));
     boundary.grid72++;boundary.orthExact+=Q(project)===bits;boundary.orthMax=Math.max(boundary.orthMax,d(p,project));
     boundary.linearMax=Math.max(boundary.linearMax,d(p,linear));boundary.radialMax=Math.max(boundary.radialMax,d(p,radial));
    }
   }else throw Error('Unexpected grid row');
  }
  const exactPole=Q(inverse)===Q(vf(poles[0]));
  const out={
   part:sha,face:t.face,pole:id,poleV:phi,rimV,stepV:delta,
   nativePoleResidual:d(pole,inverse),savedPoleResidual:nearest,polePositions:B.size,poleCopies:poles.length,
   rawVertexBitMatch:Q(pole)===Q(vf(poles[0])),analyticPoleBitMatch:exactPole,
   poleNormals:N.size,normalsBitMatch:exactBits,normalMax:summary.axisBits[1],normalFromLower:summary.chooseLower[2],
   angleControls:{average:summary.mid[2],constantAxialError:summary.axial[1]},
   poleTriangles:triangles,allTriangles:f.triangleIndices.length/3,interior:R,boundary,
   exactPositions:exactPole+boundary.grid74Exact+boundary.orthExact+R.reduce((s,r)=>s+r.exact,0), uniquePositions:unique.size+B.size
  };
  const triKey=a=>[...a].sort().join('|');
  const N0=72, grid=Array.from({length:f.vertexCount},(_,i)=>{
   if(seen.has(i))return ['pole',0,0];
   const x=Array.from(f.vertices.slice(3*i,3*i+3)),[, ,uv]=inverseBranches(s,x)[0];
   const j=Math.round((uv.v-phi)/delta),u=mod(uv.u,TAU),k=Math.round(u/D),remainder=u-k*D;
   if(j===steps&&Math.abs(remainder)>1e-3){
    const k1=mod(Math.round(u*74/TAU),74);
    return ['b'+k1,j,k1*TAU/74];
   }
   return [j+':'+mod(k,N0),j,mod(k,N0)*D];
  });
  const published=new Set();
  for(let j=0;j<f.triangleIndices.length;j+=3){
   const t=Array.from(f.triangleIndices.slice(j,j+3),k=>grid[k][0]);published.add(triKey(t));
  }
  const setRows=[];
  for(let j=0;j<4;j++){
   const match=[[],[]],samples=[];
   for(let i=0;i<N0;i++){
    const a=j===0?'pole':j+':'+i,b=j===0?'pole':j+':'+mod(i+1,N0),c=(j+1)+':'+mod(i+1,N0),d=(j+1)+':'+i;
    if(j===0){samples.push(published.has(triKey([a,c,d])));continue;}
    match[0].push([triKey([a,b,c]),triKey([a,c,d])].filter(t=>published.has(t)).length);
    match[1].push([triKey([a,b,d]),triKey([b,c,d])].filter(t=>published.has(t)).length);
   }
   setRows.push([j,match.map(q=>q.reduce((a,b)=>a+b,0)),samples.filter(Boolean).length]);
  }
  const chooser={},countByCells={};
  const rimPts=[...new Map(grid.filter(r=>r[1]===5).map(r=>[r[0],r])).values()].sort((a,b)=>a[2]-b[2]);
  for(let i=0;i<N0;i++){
   const l=i*D,r=l+D,A='4:'+i,B='4:'+mod(i+1,N0);
   const inside=rimPts.filter(p=>p[2]>l+1e-9&&p[2]<r-1e-9).map(p=>p[0]);
   const E=['5:'+i,...inside,'5:'+mod(i+1,N0)];
   const bouts=[];
   for(let k=0;k<E.length;k++){
    const trs=[];
    for(let q=0;q<E.length-1;q++)trs.push(triKey([q<k?A:B,E[q],E[q+1]]));
    trs.push(triKey([A,B,E[k]]));
    if(trs.every(t=>published.has(t)))bouts.push(k);
   }
   const v=[inside.length,...bouts].join(':');
   chooser[v]=(chooser[v]??0)+1;
   countByCells[inside.length]=(countByCells[inside.length]??0)+1;
  }
  out.connectivity={total:published.size,rows:setRows,rimSwitch:chooser,cells:countByCells};
  console.log(JSON.stringify(out));

}
