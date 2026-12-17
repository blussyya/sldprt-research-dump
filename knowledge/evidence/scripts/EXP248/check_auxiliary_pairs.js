'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(p.join(source,'src/parasolid/partition'));
const {extractDisplayLists}=require(p.join(source,'src/display'));
const H=b=>createHash('sha256').update(b).digest('hex');
const stats={}, rows=[], seen=new Set(), ranges=[];
const inc=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const norm=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function planeFit(K,V,frames,part){
 const n=V.length,p0=V[0];
 const X=V.map(p=>sub(p,p0)), lens=X.map(norm), i=lens.indexOf(Math.max(...lens));
 if(lens[i]<1e-9)return null;
 const xs=X[i].map(x=>x/lens[i]), xr=X.map(p=>dot(p,xs));
 const pr=X.map((p,k)=>p.map((v,j)=>v-xs[j]*xr[k]));
 const heights=pr.map(norm), b=heights.indexOf(Math.max(...heights));
 if(heights[b]<1e-9)return null;
 const ys=pr[b].map(y=>y/heights[b]), yr=X.map(p=>dot(p,ys));
 const N=cross(xs,ys);
 const evaluate=t=>{
  const grad=[0,1].map(c=>{
   const dx=(t[i][c]-t[0][c])/xr[i];
   const dy=(t[b][c]-t[0][c]-dx*xr[b])/yr[b];
   return [dx,dy];
  });
  const residuals=[];
  for(let j=1;j<n;j++){
   if(j===i||j===b||[0,i,b].some(q=>norm(sub(V[j],V[q]))<1e-9))continue;
   residuals.push(Math.hypot(...grad.map(([a,b],c)=>a*xr[j]+b*yr[j]+t[0][c]-t[j][c])));
  }
  return {tested:residuals.length,within:residuals.filter(e=>e<=1e-5).length,
    max:residuals.length?Math.max(...residuals):null, scales:grad.map(norm),
    gradientDot:dot(...grad),
    rank:Math.abs(grad[0][0]*grad[1][1]-grad[0][1]*grad[1][0])>1e-9?2:
    grad.map(norm).some(v=>v>1e-9)?1:0};
 };
 const pair=evaluate(K), shifted=evaluate(K.map((x,j)=>K[(j+1)%K.length]));
 const gr=[0,1].map(c=>{
  const dx=(K[i][c]-K[0][c])/xr[i],dy=(K[b][c]-K[0][c]-dx*xr[b])/yr[b];
  return xs.map((x,j)=>x*dx+ys[j]*dy);
 });
 const prediction=gr.map((g,c)=>{
  const axis=[0,1,2].sort((a,b)=>Math.abs(g[b])-Math.abs(g[a]))[0], sign=Math.sign(g[axis]);
  const aligned=norm(g.map((x,i)=>x/norm(g)-(i===axis?sign:0)))<=1e-5;
  const proj=V.map(v=>v[axis]*sign), faceMin=Math.min(...proj), faceMax=Math.max(...proj);
  const partMin=(sign>0?part.min[axis]:-part.max[axis]),partMax=(sign>0?part.max[axis]:-part.min[axis]);
  const result={axis,sign,aligned};
  for(const [key,o] of [['world',0],['partMin',partMin],['faceMin',faceMin],
    ['partCenter',(partMax+partMin)/2],['faceCenter',(faceMax+faceMin)/2]]){
   result[key]=Math.max(...K.map((t,i)=>Math.abs((proj[i]-o)/part.diag-t[c])));
  }
  result.withFirst=Math.max(...K.map((t,i)=>Math.abs((proj[i]-proj[0])/part.diag+K[0][c]-t[c])));
  return result;
 });
 const or=[0,1].map(c=>K[0][c]-dot(gr[c],p0));
 const alignment={};
 if(frames.length===2){
  for(let i=0;i<n;i++){
   const x=frames.map(b=>[0,1,2].map(j=>b.readFloatLE(12*i+4*j)));
   const sim=(a,b)=>dot(a,b)/(norm(a)*norm(b));
   for(const sign of [1,-1])for(const flip of [0,1]){
    const q=sim(x[0],gr[flip]), r=sim(x[1],gr[1-flip]);
    const k=[flip,sign,Math.sign(r)].join(',');
    alignment[k]=(alignment[k]??0)+Number(sign*q>=1-1e-5&&Math.abs(r)>=1-1e-5);
   }
  }
 }
 return {pair,shifted,plane:Math.max(...X.map(p=>Math.abs(dot(N,p)))),compared:n,
  prediction,alignment,unitGradient:gr.map(g=>g.map(x=>x/norm(g))),gradScale:pair.scales,origin:or,
  bboxScale:part.extent.map(x=>x*pair.scales[0]),
  diagScale:part.diag*pair.scales[0]};
}
function cylinderAxis(K,V,m){
 const A=m.direction, H=V.map(v=>dot(A,v));
 if(norm(A)<1-1e-5||norm(A)>1+1e-5||Math.max(...H)-Math.min(...H)<=1e-6)return null;
 const maxError=K[0].map((_,j)=>[-1,1].map(s=>Math.max(...K.map((r,i)=>Math.abs(r[j]-K[0][j]-(H[i]-H[0])*s)))));
 return maxError;
}
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), d=H(bytes);
  if(seen.has(d))continue;seen.add(d);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
  const ds=map.streams.find(s=>s.type==='DisplayLists');if(!ds)continue;
  const b=Buffer.from(streams(bytes)[ds.name]);
  const faces=extractDisplayLists(b,false).faces;
  const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
  for(const f of faces)for(let i=0;i<f.vertices.length;i++){
   const j=i%3;min[j]=Math.min(min[j],f.vertices[i]);max[j]=Math.max(max[j],f.vertices[i]);
  }
  const extent=sub(max,min),part={min,max,extent,diag:norm(extent)};
  for(const f of faces){
   const m=f.metadata;
   if(!m)continue;
   inc('metadata');
   if(m.auxiliaryArrays.length!==3)continue;
   const a=m.auxiliaryArrays[0],n=a.header[3];
   if(!n)continue;
   const u=Buffer.from(a.raw), k=m.typeTag;
   const C=Array.from({length:n},(_,i)=>[u.readFloatLE(i*8),u.readFloatLE(i*8+4)]);
   const V=Array.from({length:f.vertexCount},(_,i)=>Array.from(f.vertices.slice(3*i,3*i+3)));
   const key=k??'noTag';
   inc('faces.'+key);inc('pairs.'+key,n);
   inc('ratio.'+(n===f.vertexCount?'one':n===2*f.vertexCount?'two':'other'));
   inc('withNativeScalars',Number(m.scalarFlag));
   inc('withTangentFrames',Number(m.auxiliaryArrays[1].header[3]>0&&m.auxiliaryArrays[2].header[3]>0));
   inc('zeroFirst',C.filter(x=>x[0]===0).length);inc('zeroSecond',C.filter(x=>x[1]===0).length);
   inc('withinUnitSquare',C.filter(x=>x.every(y=>y>=-1&&y<=1)).length);
   inc('nonFinite',C.filter(x=>x.some(y=>!Number.isFinite(y))).length);
   if(n===2*f.vertexCount){
    inc('doubleAdjacentDuplicate',Number(V.every((_,i)=>C[2*i].every((x,j)=>x===C[2*i+1][j]))));
    inc('doubleHalfDuplicate',Number(V.every((_,i)=>C[i].every((x,j)=>x===C[n/2+i][j]))));
   }
   const plane=k===4001&&n===f.vertexCount?planeFit(C,V,m.auxiliaryArrays.slice(1).filter(a=>a.header[3]===f.vertexCount).map(a=>Buffer.from(a.raw)),part):null;
   if(plane){
    inc('plane.fitted');
    inc('plane.heldoutFace',plane.pair.tested>0);
    inc('plane.rank'+plane.pair.rank);
    inc('plane.heldoutPass',plane.pair.tested>0&&plane.pair.within===plane.pair.tested);
    inc('plane.heldoutPassRank'+plane.pair.rank,plane.pair.tested>0&&plane.pair.within===plane.pair.tested);
    inc('plane.heldoutVerts',plane.pair.tested);
    inc('plane.passedVerts',plane.pair.within);
    inc('plane.shiftedPass',plane.shifted.tested>0&&plane.shifted.within===plane.shifted.tested);
    inc('plane.shiftedVerts',plane.shifted.within);
    for(const row of plane.prediction){
     inc('plane.axisAligned',row.aligned);
     for(const key of ['world','partMin','faceMin','partCenter','faceCenter','withFirst'])
      inc('plane.projection.'+key,row[key]<=1e-5);
    }
   }
   const axial=k===4002&&n===f.vertexCount?cylinderAxis(C,V,m):null;
   if(axial){
    inc('cylinder.variedAxis');
    inc('cylinder.firstAxial',Math.min(...axial[0])<=1e-7);
    inc('cylinder.secondAxial',Math.min(...axial[1])<=1e-7);
   }
   rows.push([d.slice(0,8),map.version,ds.id,m.rawId,m.offset,key,n,f.vertexCount,plane,axial]);
   const mapped=ds.spans.some(([x,z,t])=>t==='displayMetadata'&&x<=a.offset&&a.end<=z);
   inc('inMappedMetadata',mapped);
   ranges.push([d,ds.id,m.rawId,key,a.offset,a.offset+16,a.end,n,f.vertexCount,Number(mapped)]);
   if(plane){
    inc('plane.diagBoth',plane.gradScale.every(x=>Math.abs(x*part.diag-1)<=1e-5));
    inc('plane.maxExtentBoth',plane.gradScale.every(x=>Math.abs(x*Math.max(...extent)-1)<=1e-5));
   }
  }
 }
}
const data=Buffer.from(JSON.stringify(ranges.sort((a,b)=>a[0].localeCompare(b[0])||a[4]-b[4])));
fs.writeFileSync(process.argv[5],Z.gzipSync(data));
console.log(JSON.stringify({stats,rows,rangesSHA256:H(data)},null,2));
