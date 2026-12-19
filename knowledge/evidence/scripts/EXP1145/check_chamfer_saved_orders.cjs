'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,prediction]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display');
const SHA=x=>createHash('sha256').update(x).digest('hex');
const point=v=>v.map(x=>Math.fround(x)||0).join(':');
const group=v=>[...new Set(v.map(point))].sort().join('|');
const norm=x=>JSON.stringify(x.map(point));
const bit=new DataView(new ArrayBuffer(4));
const f32=x=>{bit.setFloat32(0,x,true);return bit.getUint32(0,true);};
const exact=v=>JSON.stringify(v.map(x=>x.map(f32)));
const tris=q=>q.length===3?q:[2,3,1,1,3,0].map(i=>q[i]);
const rotate=(V,i)=>V.map((_,j)=>V[(j+i)%V.length]);
const f0=(a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2];
function oriented(F){
 const Q=F.positions;
 const G0=(G.dot(G.cross(G.sub(Q[1],Q[0]),G.sub(Q[2],Q[1])),F.normal)>0);
 return G0?Q:[Q[0],...Q.slice(1).reverse()];
}
const W=new Map(),data=JSON.parse(fs.readFileSync(prediction));
for(const q of data){
 const [Q]=q.checks;
 if(!Q)continue;
 const predictions=new Map(),shapes={bevel:0,corner:0,ignored:0};
 for(const F of Q.faces){
  const n=F.positions.length;
  if((n!==3&&n!==4)||new Set(F.positions.map(point)).size!==n){shapes.ignored++;continue;}
  const R=oriented(F),X=group(R);
  shapes[F.kind]++;
  const form={input:F.positions,outward:R,clockwise:[R[0],...R.slice(1).reverse()]};
  const choose=(R,x)=>{const a=R.indexOf(x);return rotate(R,a);};
  form.lowWorld=choose(R,R.slice().sort(f0)[0]);
  form.highWorld=choose(R,R.slice().sort(f0).at(-1));
  if(F.axis){
   const k=x=>G.dot(F.axis,G.sub(x,R[0]));
   const ordered=R.slice().sort((a,b)=>k(a)-k(b)||f0(a,b));
   form.lowAxis=choose(R,ordered[0]);form.highAxis=choose(R,ordered.at(-1));
  }
  const output=Object.fromEntries(Object.entries(form).map(([k,r])=>[k,[norm(tris(r)),exact(tris(r))]]));
  const possible=[];
  for(const side of [1,-1]){
   const S0=side===1?R:[R[0],...R.slice(1).reverse()];
   for(let i=0;i<R.length;i++){
    const V=tris(rotate(S0,i));
    possible.push({side,i,bit:exact(V),normalized:norm(V)});
   }
  }
  if(!predictions.has(X))predictions.set(X,[]);
  predictions.get(X).push({key:F.key,kind:F.kind,output,possible});
 }
 W.set(q.file,{displayShape:shapes,predictions});
}
const out=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=SHA(raw),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const S=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync),rows=[],eligible={triangle:0,quad:0};
 for(const [i,f]of S.faces.entries()){
  const n=f.triangleIndices.length;
  if(n!==3&&n!==6)continue;
  const V=[...f.triangleIndices].map(x=>Array.from(f.vertices.slice(x*3,x*3+3)));
  const distinct=new Set(V.map(point)).size;
  if((n===3&&distinct!==3)||(n===6&&distinct!==4))continue;
  eligible[n===3?'triangle':'quad']++;
  const key=group(V),A=Q.predictions.get(key)??[],a=exact(V),b=norm(V);
  for(const r of A){
   const rules=Object.entries(r.output).filter(([k,v])=>v[1]===a).map(([k])=>k);
   rows.push({face:i,raw:f.metadata?.rawId??null,key:r.key,kind:r.kind,identifiedCandidates:A.length,
              rules,normalized:r.possible.filter(x=>x.normalized===b).map(x=>[x.side,x.i]),
              exact:r.possible.filter(x=>x.bit===a).map(x=>[x.side,x.i])});
  }
 }
 out.push({file:h,displayShape:Q.displayShape,eligible,rows,displayErrors:S.errors.length});
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
