'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(p.join(source,'src/parasolid/partition'));
const {extractDisplayLists}=require(p.join(source,'src/display'));
const H=b=>createHash('sha256').update(b).digest('hex');
const out={}, rows=[], types={}, seen=new Set(), ranges=[];
let maxCrossError=0;
function inc(k,n=1){out[k]=(out[k]??0)+n;}
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const error=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const vec=(a,i)=>[0,1,2].map(x=>a.readFloatLE(12*i+4*x));
const norm=a=>Math.hypot(...a);
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), d=H(bytes);
  if(seen.has(d))continue;seen.add(d);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
  const ds=map.streams.find(s=>s.type==='DisplayLists');if(!ds)continue;
  const b=Buffer.from(streams(bytes)[ds.name]);
  for(const f of extractDisplayLists(b,false).faces){
   const m=f.metadata;
   if(!m)continue;
   const tan=m.auxiliaryArrays.at(-2),bt=m.auxiliaryArrays.at(-1);
   if(!tan.header[3]&&!bt.header[3])continue;
   inc('nonemptyFaces');
   const containing=ds.spans.some(([a,z,type])=>type==='displayMetadata'&&a<=tan.offset&&bt.end<=z);
   inc('inMappedMetadata',Number(containing));
   inc('lengthKeys.'+tan.header[3]+','+bt.header[3]+','+f.vertexCount);
   if(tan.header[3]!==f.vertexCount||bt.header[3]!==f.vertexCount){inc('facesLengthMismatch');continue;}
   inc('sameVertexCountFaces');
   const x=Buffer.from(tan.raw), y=Buffer.from(bt.raw);
   const c={};
   const test=(k,yes)=>{inc(k,Number(yes));c[k]=(c[k]??0)+Number(yes);};
   for(let i=0;i<f.vertexCount;i++){
    const T=vec(x,i), B=vec(y,i),N=Array.from(f.normals.slice(3*i,3*i+3));
    const W=cross(T,B), l=norm(W);
    let k=(i+1)%f.vertexCount;
    const nextNormal=k=>Array.from(f.normals.slice(3*k,3*k+3));
    while(k!==i&&error(N,nextNormal(k))<=1e-5)k=(k+1)%f.vertexCount;
    const swapped=cross(vec(x,k),vec(y,k)), sl=norm(swapped);
    const tol=1e-5;
    inc('vertices');
    test('tUnit',Math.abs(norm(T)-1)<=tol);
    test('bUnit',Math.abs(norm(B)-1)<=tol);
    test('tPerpNormal',Math.abs(dot(T,N))<=tol);
    test('bPerpNormal',Math.abs(dot(B,N))<=tol);
    test('tPerpB',Math.abs(dot(T,B))<=tol);
    test('crossPositive',error(W,N)<=tol);
    test('crossNegative',error(W,N.map(x=>-x))<=tol);
    test('Tzero',norm(T)<=1e-12);
    test('Bzero',norm(B)<=1e-12);
    test('normalizable',l>1e-12);
    if(l>1e-12)maxCrossError=Math.max(maxCrossError,Math.min(error(W.map(x=>x/l),N),error(W.map(x=>-x/l),N)));
    if(l>1e-12){
     test('normCrossPositive',error(W.map(x=>x/l),N)<=tol);
     test('normCrossNegative',error(W.map(x=>-x/l),N)<=tol);
    }
    if(k!==i&&l>1e-12&&sl>1e-12){
     test('differentNormalCompared',true);
     test('correctIndexAligned',Math.min(error(W.map(x=>x/l),N),error(W.map(x=>-x/l),N))<=tol);
     test('shiftWrongNormalAligned',Math.min(error(swapped.map(x=>x/sl),N),error(swapped.map(x=>-x/sl),N))<=tol);
    }
    if(m.typeTag===4002){
     const a=m.direction, d=norm(a), t=norm(T), br=norm(B);
     test('cylinderVertices',true);
     test('axisComparable',d>1e-12&&t>1e-12&&br>1e-12);
     if(t>1e-12&&br>1e-12&&d>1e-12){
      const y=Math.abs(dot(T,a))/(d*t),z=Math.abs(dot(B,a))/(d*br);
      test('v1Axis.v2Circumferential',Math.abs(y-1)<=tol&&z<=tol);
      test('v2Axis.v1Circumferential',Math.abs(z-1)<=tol&&y<=tol);
     }
    }
    test('repeatFrame',i>0&&error(T,vec(x,i-1))<=tol&&error(B,vec(y,i-1))<=tol);
   }
   if(f.vertexCount>0){
    types[m.typeTag]=(types[m.typeTag]??0)+1;
    ranges.push([d,ds.id,m.rawId,tan.offset,tan.offset+16,tan.end,bt.offset,bt.offset+16,bt.end,Number(containing)]);
    rows.push([d.slice(0,8),map.version,ds.id,m.rawId,m.typeTag,f.vertexCount,c]);
   }
  }
 }
}

const raw=Buffer.from(JSON.stringify(ranges.sort((a,b)=>a[0].localeCompare(b[0])||a[3]-b[3])));
fs.writeFileSync(process.argv[5],Z.gzipSync(raw));
console.log(JSON.stringify({counts:out,types,maxCrossError,rows,rangesSHA256:H(raw)},null,2));
