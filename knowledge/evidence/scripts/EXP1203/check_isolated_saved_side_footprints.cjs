'use strict';

// Open the saved mesh only after the source prediction is complete.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source]=process.argv.slice(2).map(x=>path.resolve(x));
const D=require(reader+'/src/display');
const {dot,sub,cross,norm,dist,unit}=require(reader+'/src/geom/eval');
const W=new Map(),rows=[],counts={};
const buf=new ArrayBuffer(4),data=new DataView(buf);
function f32(i){data.setUint32(0,i,true);return data.getFloat32(0,true);}
function u32(x){data.setFloat32(0,x,true);return data.getUint32(0,true);}
const pc=a=>a.map(x=>x===0x80000000?0:x).join(':');
const v3=a=>Array.from({length:a.length/3},(_,i)=>a.slice(i*3,i*3+3));
const pts=a=>[...new Map(v3(a).map(p=>[pc(p),p])).values()];
const key=a=>pts(a).map(pc).sort().join('|');
const order=a=>a.join(':');
const bitsZero=a=>a.map(x=>x===0x80000000?0:x);
const close=(a,b,e)=>a.every(x=>b.some(y=>Math.hypot(...x.map((v,i)=>v-y[i]))<=e));
const compareTol=(a,b)=>{
  const A=pts(a).map(x=>x.map(f32)),B=pts(b).map(x=>x.map(f32));
  const e=Math.max(2e-9,Math.max(...A.flat().map(Math.abs))*2e-7);
  return A.length===B.length&&close(A,B,e)&&close(B,A,e);
};
const triangleSet=(v,reversed=false)=>{
  const T=[];
  for(let j=0;j<v.length;j+=9){
    const p=v3(v.slice(j,j+9)).map(pc);
    if(reversed)T.push(p.slice().sort().join('/'));
    else T.push([p,p.slice(1).concat(p[0]),[p[2],p[0],p[1]]].map(q=>q.join('/')).sort()[0]);
  }
  return T.sort().join('|');
};
const lo=V=>[0,1,2].map(k=>V.reduce((x,p)=>Math.min(x,p[k]),Infinity));
const hi=V=>[0,1,2].map(k=>V.reduce((x,p)=>Math.max(x,p[k]),-Infinity));
const keyIds=ids=>ids.slice().sort((a,b)=>a-b).join(':');
function predictedRectangle(p){
  const v=[15,6,0,3].map(i=>p.slice(i,i+3).map(f32));
  const u=sub(v[1],v[0]),w=sub(v[3],v[0]),L=norm(u),W=norm(w);
  return {v,l:lo(v),h:hi(v),u:unit(u),w:unit(w),n:unit(cross(u,w)),L,W};
}
function snapshot(F){
  const v=[];
  for(let i=0;i<F.vertices.length;i+=3)v.push(Array.from(F.vertices.slice(i,i+3)));
  if(v.length<4||v.length>10000||F.triangleIndices.length<6||!v.every(p=>p.every(Number.isFinite)))return null;
  const use=[...new Set(F.triangleIndices)];
  if(use.some(i=>!v[i]))return null;
  const used=use.map(i=>v[i]);
  return {v,used,l:lo(used),h:hi(used),t:F.triangleIndices};
}
function classify(R,S){
  const e=Math.max(2e-9,2e-7*Math.max(...R.v.flat().map(Math.abs)),1e-7*Math.max(R.L,R.W));
  if(S.l.some((q,i)=>Math.abs(q-R.l[i])>e||Math.abs(S.h[i]-R.h[i])>e))return null;
  if(R.v.some(q=>!S.used.some(p=>dist(p,q)<=e)))return null;
  let area=0,n=0,interior=0,between=0;
  const extra=[];
  for(const p of S.used){
    const d=sub(p,R.v[0]),u=dot(d,R.u),w=dot(d,R.w);
    if(Math.abs(dot(d,R.n))>e||u< -e||u>R.L+e||w< -e||w>R.W+e)return null;
    const atU=Math.min(Math.abs(u),Math.abs(u-R.L))<=e;
    const atW=Math.min(Math.abs(w),Math.abs(w-R.W))<=e;
    if(!atU&&!atW)interior++;
    else if(atU!==atW){
      between++;
      const j=atU?(Math.abs(u)<Math.abs(u-R.L)?3:1):(Math.abs(w)<Math.abs(w-R.W)?0:2);
      extra.push({p,side:j,e});
    }
  }
  const edges=new Map(), tris=new Set();
  for(let j=0;j<S.t.length;j+=3){
    const ids=Array.from(S.t.slice(j,j+3));
    const [p,q,r]=ids.map(i=>S.v[i]);
    const a=norm(cross(sub(q,p),sub(r,p)))/2;
    if(a<=1e-18)continue;
    const word=keyIds(ids);
    if(tris.has(word))return null;
    tris.add(word);
    for(let k=0;k<3;k++){
      const pair=keyIds([ids[k],ids[(k+1)%3]]);
      edges.set(pair,(edges.get(pair)??0)+1);
    }
    area+=a;n++;
  }
  if(n<2||Math.abs(area-R.L*R.W)>Math.max(1e-12,R.L*R.W*2e-6)||
     [...edges.values()].some(c=>c>2))return null;
  for(const [edge,N]of edges){
    if(N!==1)continue;
    const [p,q]=edge.split(':').map(i=>sub(S.v[Number(i)],R.v[0]));
    const ends=[[dot(p,R.u),dot(q,R.u),R.L],[dot(p,R.w),dot(q,R.w),R.W]];
    if(!ends.some(([a,b,d])=>Math.abs(a)<=e&&Math.abs(b)<=e||
                                 Math.abs(a-d)<=e&&Math.abs(b-d)<=e))return null;
  }
  return {triangles:n,interior,between,extra};
}
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
for(const r of JSON.parse(fs.readFileSync(source,'utf8')).rows){
  if(!W.has(r[0]))W.set(r[0],[]);
  W.get(r[0]).push(r);
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file));
  const h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
  if(!Q)continue;W.delete(h);
  const cached=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
  const all=[];
  const footprints=cached.faces.map((f,i)=>[i,snapshot(f)]).filter(x=>x[1]);
  const exact=new Map();
  for(const [idx,f]of cached.faces.entries()){
    if(f.triangleIndices.length!==6)continue;
    const p=[];
    for(const k of f.triangleIndices)for(let i=0;i<3;i++)p.push(u32(f.vertices[3*k+i]));
    if(pts(p).length!==4)continue;
    const sig=key(p);
    if(!exact.has(sig))exact.set(sig,[]);
    exact.get(sig).push([idx,p]);all.push([idx,p]);
  }
  for(const [h,i,c,owner,child,mode,rev,form,n,quads]of Q){
    const result=[],found=new Set();
    for(const [id,offset,p,shifted]of quads){
      const sig=key(p),hits=exact.get(sig)??[];
      const shiftHits=(exact.get(key(shifted))??[]).length;
      const approx=hits.length?hits:all.filter(([_,x])=>compareTol(p,x));
      const matched=approx.length===1;
      const raw=hits.length===1?hits[0][1]:null;
      const strict=raw!==null&&order(p)===order(raw);
      const zero=raw!==null&&order(bitsZero(p))===order(bitsZero(raw));
      const tris=raw!==null&&triangleSet(p)===triangleSet(raw);
      const unor=raw!==null&&triangleSet(p,true)===triangleSet(raw,true);
      bump('predictedQuads');bump('uniqueToleranceCornerSet',+matched);
      bump('uniqueFloat32CornerSet',+(hits.length===1));bump('byteExact',+strict);
      bump('signedZeroNormalizedExact',+zero);bump('sameOrientedTrianglesUnordered',+tris);
      bump('sameUnorientedTrianglesUnordered',+unor);bump('shiftedCornerSets',shiftHits);
      if(matched)found.add(approx[0][0]);
      const rect=predictedRectangle(p), shiftedRect=predictedRectangle(shifted);
      const fullFoot=[], shift=[];
      for(const [j,F]of footprints){
        if(F.used.length<4)continue;
        const t=classify(rect,F), s=classify(shiftedRect,F);
        if(t)fullFoot.push([j,t.triangles,t.interior,t.between]);
        if(s)shift.push(j);
      }
      bump('uniqueFiniteFootprint',+(fullFoot.length===1));
      bump('finiteFootprintNotTwoTriangles',+(fullFoot.length===1&&fullFoot[0][1]>2));
      bump('finiteFootprintPreviouslyMissing',+(fullFoot.length===1&&!matched));
      bump('finiteFootprintInteriorVertices',+(fullFoot.length===1&&fullFoot[0][2]>0));
      bump('shiftedFootprint',shift.length);
      result.push([id,offset,hits.map(x=>x[0]),approx.map(x=>x[0]),strict,zero,tris,unor,shiftHits,fullFoot,shift]);
    }
    const full=result.every(r=>r[4])&&found.size===n;
    const allCorners=result.every(r=>r[2].length===1)&&found.size===n;
    const allTolerance=result.every(r=>r[3].length===1)&&found.size===n;
    bump('extrusions');bump('allSidesExact',+full);bump('allSidesFloat32Corners',+allCorners);bump('allSidesToleranceCorners',+allTolerance);
    rows.push([h,i,c,owner,child,mode,rev,form,n,result,full,allCorners,allTolerance]);
  }
}
if(W.size)throw Error('fixture missing');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]);
console.log(JSON.stringify({counts,rows},null,1));
