'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,report,root,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),G=require(reader+'/src/geom/eval'),{build}=require(reader+'/src/brep/native');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},W=new Map(),out=[],counts={};
const T=1e-9,A=1e-10,bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const q of JSON.parse(fs.readFileSync(report)).rows){
 const [_,id,code,,,mode,,,,,D,baseline]=q;
 if(code>=10000||mode!==0||D.length!==1||!baseline)continue;
 if(!W.has(id))W.set(id,[]);
 W.get(id).push(q);
}
for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,n)),digest=createHash('sha256').update(raw).digest('hex');
 if(!W.has(digest))continue;
 const cases=W.get(digest);W.delete(digest);
 const all=P.streams(raw,codec),S=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,digest+'.json.gz'))));
 for(const [short,sha,code,stream,a,mode,b,plane,N0,U0,D,baseline]of cases){
  const rf=ix.streams.find(s=>s.id===stream)?.name,partition=rf?.replace(/-ResolvedFeatures$/,'-Partition');
  let G0;
  try{G0=build(P.assemble(S,partition,codec,{}).parsed);}catch{bump('nativeError');continue;}
  const r={file:sha,code,stream,plane,poseOffset:b,endSpecOffset:a};
  const U=G.unit(U0),caps=[];
  if(G0.bodies.length!==1||Math.abs(G.norm(U0)-1)>A){bump('otherBody');continue;}
  const projection=p=>G.dot(G.sub(p,N0),U);
  const invalid=G0.faces.some(({surface:s})=>{
   if(s.type==='plane'){
    const axial=Math.abs(G.dot(s.n,U));
    if(Math.abs(axial-1)<=A){caps.push(projection(s.p));return false;}
    return axial>A;
   }
   return !['cylinder','cone'].includes(s.type)||Math.abs(Math.abs(G.dot(s.a,U))-1)>A;
  });
  if(invalid){bump('unexpectedSupport');continue;}
  caps.sort((x,y)=>x-y);
  const C=caps.filter((x,i)=>!i||x-caps[i-1]>T);
  if(C.length!==2){bump('otherCapCount');continue;}
  const [lo,hi]=C,d=hi-lo;
  if([...G0.vertices.values()].some(({p})=>Math.min(Math.abs(projection(p)-lo),Math.abs(projection(p)-hi))>T)){
   bump('intermediateVertices');continue;
  }
  if(Math.min(Math.abs(lo),Math.abs(hi))>T||d<=T){bump('capNotOnSketch');continue;}
  const winners=D[0].filter(x=>Math.abs(x[2]-d)<=T);
  out.push({...r,faceCount:G0.faces.length,vertexCount:G0.vertices.size,
            axisSide:Math.abs(lo)<=T?1:-1,matches:winners.map(([at,shift,v])=>[at,shift,Math.abs(v-d)])});
 }
}
if(W.size)throw Error('missing fixtures');
console.log(JSON.stringify({counts,rows:out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream)},null,1));
