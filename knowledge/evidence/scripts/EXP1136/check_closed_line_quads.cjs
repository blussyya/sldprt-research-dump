'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,src]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display');
const sha=x=>createHash('sha256').update(x).digest('hex');
const pack=new DataView(new ArrayBuffer(4));
const n=x=>{pack.setFloat32(0,x,true);return pack.getUint32(0,true);};
const pos=v=>v.map(x=>Math.fround(x)||0).join(':');
const canonical=v=>[...new Set(v.map(pos))].sort().join('|');
const uniq=v=>[...new Map(v.map(x=>[pos(x),x])).values()];
const ordered=v=>JSON.stringify(v.map(x=>x.map(n)));
const normalized=v=>JSON.stringify(v.map(pos));
const distances=(A,B)=>{
 if(A.length!==4||B.length!==4)return Infinity;
 const d=A.map(x=>B.map(y=>G.dist(x,y)));
 let best=Infinity;
 for(let a=0;a<4;a++)for(let b=0;b<4;b++)for(let c=0;c<4;c++)if(a!==b&&a!==c&&b!==c){
  best=Math.min(best,Math.max(d[0][a],d[1][b],d[2][c],d[3][6-a-b-c]));
 }
 return best;
};
const P=JSON.parse(fs.readFileSync(src)),source=new Map(),all=[];
for(const r of P.rows){
 const normal=G.unit(r.normal),h=r.reverse?-r.depth:r.depth;
 const cases={tested:[0,h],flipped:[0,-h],displaced:[1e-6,h+1e-6]};
 const predicted={};
 for(const [name,[a,b]]of Object.entries(cases)){
  const u=G.mul(normal,a),v=G.mul(normal,b);
  predicted[name]=r.lines.map(([offset,id,forward,X,Y])=>{
   const arr=[G.add(X,u),G.add(Y,u),G.add(Y,v),G.add(X,v)];
   const Q=forward===(b>a)?arr:[arr[1],arr[0],arr[3],arr[2]];
   const V=[2,3,1,1,3,0].map(i=>Q[i]);
   return {id,offset,V};
  });
 }
 if(source.has(r.file))throw Error('two presumed active configurations');
 source.set(r.file,{r,predicted});
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),key=sha(b),X=source.get(key);
 if(!X)continue;
 source.delete(key);
 const {r,predicted}=X;
 const s=D.parseSLDPRT(b,z.inflateRawSync,z.inflateSync);
 const byKey=new Map(),rows=[];
 for(const [face,f]of s.faces.entries()){
  if(f.triangleIndices.length!==6)continue;
  const V=[...f.triangleIndices].map(x=>Array.from(f.vertices.slice(x*3,x*3+3)));
  if(uniq(V).length!==4)continue;
  const key=canonical(V),row={id:[face,f.metadata?.rawId??null],V};
  if(!byKey.has(key))byKey.set(key,[]);
  byKey.get(key).push(row);
  rows.push(row);
 }
 const comparisons={};
 for(const [name,A]of Object.entries(predicted)){
  comparisons[name]=A.map(({V,offset,id})=>{
   const match=byKey.get(canonical(V))??[];
   const U=uniq(V);
   const nearest=rows.length?Math.min(...rows.map(o=>distances(U,uniq(o.V)))):null;
   return {offset,id,closestMetres:nearest,corner:match.map(x=>x.id),
    exact:match.filter(x=>ordered(x.V)===ordered(V)).map(x=>x.id),
    normalized:match.filter(x=>normalized(x.V)===normalized(V)).map(x=>x.id)};
  });
 }
 all.push({file:key,stream:r.stream,code:r.code,owner:r.owner,child:r.child,depthAt:r.depthAt,direction:r.reverse,
  eligible:rows.length,displayStats:s.stats,errors:s.errors,profileSHA256:sha(JSON.stringify(r)),comparisons});
}
if(source.size)throw Error('fixture missing');
console.log(JSON.stringify({counts:P.counts,rows:all.sort((a,b)=>a.file.localeCompare(b.file))},null,1));
