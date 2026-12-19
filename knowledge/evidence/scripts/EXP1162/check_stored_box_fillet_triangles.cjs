'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,witness,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display'),P=require(reader+'/src/parasolid/partition');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const PLANE=Buffer.concat([Buffer.from([255,255,1,0,20,0]),Buffer.from('moTransRefPlaneData_c')]);
PLANE.writeUInt16LE(PLANE.length-6,4);
function archivedBox(b){
 if(!b)return;
 const a=b.indexOf(PLANE);
 if(a<0||b.indexOf(PLANE,a+PLANE.length)>=0||a+PLANE.length+105>b.length)return;
 const p=a+PLANE.length, xs=Array.from({length:10},(_,i)=>b.readDoubleLE(p+25+i*8));
 const c=xs.slice(0,3),hi=xs.slice(3,6),lo=xs.slice(6,9),half=xs[9];
 if(!xs.every(Number.isFinite)||half<=0||hi.some((x,j)=>x<lo[j]))return;
 if(c.some((x,j)=>Math.abs(x-(hi[j]+lo[j])/2)>1e-12)||Math.abs(half-G.dist(hi,lo)/2)>1e-12)return;
 return {diagonal:2*half,word:b.readUInt32LE(p+16)};
}
function sourceCount(box,angle,radius,quality,factor){
 const dev=factor*box.diagonal/(6+1.6*quality);
 const step=2*Math.acos(Math.max(-1,Math.min(1,1-dev/radius)));
 return Math.max(1,Math.ceil(angle/Math.min(step,Math.PI/12)-1e-10));
}
const list=JSON.parse(fs.readFileSync(witness)),W=new Map(),out=[];
for(const q of list)for(const x of q.checked){
 const r=x.result;
 if(r.loopSizes?.[0]!==4||r.loopSizes.length!==1||r.arcs?.length!==2||r.rails?.length!==2)continue;
 if(r.arcs.some(a=>a.arcs?.filter(x=>x.endpoints<=1e-9&&x.center<=1e-9&&x.radius<=1e-9&&x.axis<=1e-9&&
   ((x.midpoint<=1e-9&&x.sweep<=1e-9)||(x.projectedSamples<=1e-9&&x.allInside))).length!==1))continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({stream:q.stream,code:q.code,parent:q.parent,edge:x.edge,face:r.face,displayId:r.displayId,chart:r.chart});
}
function check(c,F,box){
 const d=c.axis,y=G.cross(d,c.u),sweep=Math.atan2(G.dot(c.v,y),G.dot(c.v,c.u)),L=[];
 const angularTolerance=4e-5,positions=[];
 for(let i=0;i<F.vertices.length;i+=3){
  const v=Array.from(F.vertices.slice(i,i+3)),q=G.sub(v,c.origin),t=G.dot(q,d);
  const w=G.sub(q,G.mul(d,t)),rad=G.norm(w),angle=Math.atan2(G.dot(w,y),G.dot(w,c.u)),u=angle/sweep;
  const tol=Math.max(2e-9,2e-7*Math.max(...v.map(Math.abs)),c.radius*3e-5);
  if(Math.abs(rad-c.radius)>tol||u < -angularTolerance||u > 1+angularTolerance)return;
  const h=c.cuts.map(S=>S.height-G.dot(S.normal,w)/G.dot(S.normal,d));
  const near=[0,1].filter(j=>Math.abs(t-h[j])<=tol);
  if(Math.min(...h)>t+tol||Math.max(...h)<t-tol)return;
  positions.push({u,point:v,near,radialError:Math.abs(rad-c.radius)});
 }
 const angular=[];
 for(const x of positions.map(v=>v.u).sort((a,b)=>a-b))
  if(!angular.length||Math.abs(x-angular.at(-1))>angularTolerance)angular.push(x);
 const n=angular.length-1;
 const maxGrid=Math.max(...positions.map(x=>Math.abs(x.u-Math.round(x.u*n)/n)));
 const labels=positions.map(x=>[Math.round(x.u*n),x.near.length===1?x.near[0]:-1]);
 const bit=new DataView(new ArrayBuffer(4));
 const f32=x=>{bit.setFloat32(0,x,true);return bit.getUint32(0,true);};
 const raster=(j,k,count)=>{
  const a=sweep*j/count, offset=G.mul(G.add(G.mul(c.u,Math.cos(a)),G.mul(y,Math.sin(a))),c.radius);
  const S=c.cuts[k],h=S.height-G.dot(S.normal,offset)/G.dot(S.normal,d);
  return G.add(c.origin,G.add(offset,G.mul(d,h)));
 };
 function nativeRaster(j,k,count){
  const N=c.native;
  const y=G.cross(N.axis,N.x),sign=G.dot(N.axis,d)>=0?1:-1;
  const t0=Math.atan2(G.dot(c.u,y),G.dot(c.u,N.x));
  const t=t0+sign*sweep*j/count;
  const rho=G.mul(G.add(G.mul(N.x,Math.cos(t)),G.mul(y,Math.sin(t))),N.radius);
  const S=c.cuts[k],p=G.add(c.origin,G.mul(d,S.height));
  const h=G.dot(S.normal,G.sub(p,G.add(N.origin,rho)))/G.dot(S.normal,N.axis);
  return G.add(N.origin,G.add(rho,G.mul(N.axis,h)));
 }
 const mode=c.basis.turn<0?'single':c.basis.finSenses[0]===c.basis.finSenses[1]?'reverse':'forward';
 const streamMode=(m,j)=>m==='single'?[[j,1],[j,0],[j+1,1],[j+1,1],[j,0],[j+1,0]]:
    m==='reverse'?[[j+1,0],[j+1,1],[j,1],[j+1,0],[j,1],[j,0]]:
                  [[j,1],[j,0],[j+1,0],[j,1],[j+1,0],[j+1,1]];
 const actual=Array.from(F.triangleIndices, i=>positions[i].point.map(f32));
 function ordered(count,m,sample=raster){
  const span=Array.from({length:count},(_,j)=>streamMode(m,m==='reverse'?count-1-j:j)).flat();
  const at=span.map(([j,k])=>sample(j,k,count).map(f32));
  let tris=0;
  for(let i=0;i+2<Math.min(at.length,actual.length);i+=3){
   let good=true;
   for(let j=i;j<i+3;j++)good&&=at[j].every((x,k)=>x===actual[j][k]);
   tris+=good;
  }
  const length=count*2;
  return {triangles:tris,full:length===actual.length/3&&tris===length,predicted:length};
 }
 const count=Math.max(1,Math.ceil(Math.abs(sweep)/(Math.PI/12)-1e-10));
 const shadow=mode==='reverse'?'forward':'reverse';
 const known={mode,source:ordered(count,mode),sameGridWrongMode:ordered(count,shadow),
              measured:n>0?ordered(n,mode):null,measuredWrongMode:n>0?ordered(n,shadow):null,
              sourcePlusOne:ordered(count+1,mode)};
 if(c.native){
  known.nativeSource=ordered(count,mode,nativeRaster);
  known.nativeMeasured=n>0?ordered(n,mode,nativeRaster):null;
  if(box)known.nativeArchived21=ordered(sourceCount(box,Math.abs(sweep),c.radius,21,.025),mode,nativeRaster);
 }
 if(box){
  known.archived21=ordered(sourceCount(box,Math.abs(sweep),c.radius,21,.025),mode);
  known.archived45=ordered(sourceCount(box,Math.abs(sweep),c.radius,45,.05),mode);
  if(box.word>=1&&box.word<=105)
   known.archivedWord=ordered(sourceCount(box,Math.abs(sweep),c.radius,box.word,.05),mode);
 }
 const bitCheck=count=>{
  const Q=positions.map((x,i)=>{
   const j=Math.round(x.u*count),k=labels[i][1];
   if(k===-1)return {pass:false,residual:null};
   const a=raster(j,k,count);
   return {pass:a.every((v,m)=>f32(v)===f32(x.point[m])),eqZero:a.every((v,m)=>Math.fround(v)===x.point[m]),
           residual:G.dist(a,x.point),slot:[j,k]};
  });
  return {vertices:Q.filter(x=>x.pass).length,zeroEqualVertices:Q.filter(x=>x.eqZero).length,
          triangles:Array.from({length:F.triangleIndices.length/3},(_,i)=>{
           const v=Array.from(F.triangleIndices.slice(3*i,3*i+3),j=>Q[j]);return v.every(x=>x.pass);
          }).filter(Boolean).length,
          maxDistance:Math.max(...Q.map(x=>x.residual??0))};
 };
 return {size:n,angle:Math.abs(sweep),vertices:positions.length,triangles:F.triangleIndices.length/3,gridError:maxGrid,ordered:known,
         measured:n>0?bitCheck(n):null,six:bitCheck(6),fifteenDegrees:bitCheck(Math.max(1,Math.ceil(Math.abs(sweep)/(Math.PI/12)-1e-10))),
         endRows:positions.filter(x=>x.near.length===1).length,starts:angular[0],ends:angular.at(-1),
         radialError:Math.max(...positions.map(x=>x.radialError)),strips:[...F.stripLengths],
         chartIndices:[...F.triangleIndices].map(i=>labels[i])};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const all=P.streams(raw,codec);
 const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 const boxes=new Map([...new Set(Q.map(q=>q.stream))].map(i=>{
  const name=index.streams.find(t=>t.id===i).name.replace(/-ResolvedFeatures$/,'');
  return [i,archivedBox(all[name])];
 }));
 const S=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 const rows=[];
 for(const {chart,...q}of Q){
  const hits=[];
  for(const [i,f]of S.faces.entries()){
   if(!f.metadata||f.metadata.rawId!==q.displayId||(f.vertices?.length??0)<9)continue;
   const r=check(chart,f,boxes.get(q.stream));
   if(r)hits.push({index:i,...r});
  }
  rows.push({...q,radius:chart.radius,storedBox:boxes.get(q.stream)??null,checks:hits});
 }
 out.push({file:h,faces:S.faces.length,rows});
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out,null,1));
