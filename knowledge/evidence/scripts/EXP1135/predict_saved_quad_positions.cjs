'use strict';

// Build all positions before the display witness is opened.
const fs=require('node:fs'),path=require('node:path');
const [reader,source,depthReport,orientationReport]=process.argv.slice(2).map(p=>path.resolve(p));
const G=require(reader+'/src/geom/eval');
const [file,stream,owner]=['4803f393',9,574];
const load=p=>JSON.parse(fs.readFileSync(p));
const inScope=r=>r.file.startsWith(file)&&r.stream===stream;
const rows=load(source).rows.filter(r=>inScope(r)&&r.owner===owner);
const depth=load(depthReport).filter(r=>inScope(r)&&r.owner===owner);
if(!rows.length||depth.length!==1)throw Error('scope missing');
const contour=load(orientationReport).rows.filter(inScope);
const forward=new Map(contour.map(r=>[r.at,r.forward]));
const [level]=depth;
const dx=1e-6;
const cases={source:[level.nearLevel,level.farLevel],opposite:[-level.nearLevel,-level.farLevel],
             shifted:[level.nearLevel+dx,level.farLevel+dx]};
const points=([A,B],normal,forward,[near,far])=>{
 const pose=(Q,h)=>G.add(Q,G.mul(G.unit(normal),h));
 const Q=[pose(A,near),pose(B,near),pose(B,far),pose(A,far)];
 const order=forward===(far>near)?Q:[Q[1],Q[0],Q[3],Q[2]];
 return [2,3,1,1,3,0].map(i=>order[i]);
};
const serialPositions=r=>r.map(x=>Array.from(new Float32Array(x)).map(v=>Object.is(v,-0)?'-0':v));
const seen=new Map();
for(const r of rows)for(const p of r.primary){
 const at=p[3],direction=forward.get(at);
 if(p[2]!=='line'||direction===undefined)continue;
 const predictions=Object.fromEntries(Object.entries(cases).map(([k,v])=>[
  k,serialPositions(points(p.slice(4,6),r.normal,direction,v))]));
 const previous=seen.get(at);
 if(previous){
  if(previous.p!==p[0]||JSON.stringify(previous.predictions)!==JSON.stringify(predictions))
   throw Error('repeated side names disagree');
  previous.sideAt.push(r.at);
 }else seen.set(at,{sideAt:[r.at],sketchAt:at,p:p[0],predictions});
}
if(seen.size!==4||forward.size!==4)throw Error('expected one complete four-side contour');
console.log(JSON.stringify({file:level.file,stream,owner,positions:[...seen.values()].sort((a,b)=>a.p-b.p)},null,1));
