'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source,charts,display]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display');
const tau=Math.PI*2,angTol=4e-5,W=new Map();
const idx=q=>[q.file,q.stream,q.at].join(':');
const A=new Map(JSON.parse(fs.readFileSync(source)).rows.map(q=>[idx(q),q]));
const B=new Map(JSON.parse(fs.readFileSync(charts)).report.filter(q=>q.matches.length===1).map(q=>[idx(q),q.matches[0].privateRingChart]));
for(const q of JSON.parse(fs.readFileSync(display)).rows){
 if(q.tests.length!==1||!A.has(idx(q))||!B.has(idx(q)))continue;
 const d=q.tests[0];
 if(d.innerGrid.count!==d.outerGrid.count||!d.innerGrid.regular||!d.outerGrid.regular||d.phaseGap>angTol)continue;
 const b=B.get(idx(q));
 if(b.inner.length!==1||b.outer.length!==1)continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({...q,source:A.get(idx(q)),chart:b,n:d.innerGrid.count,displayIndex:d.displayIndex});
}
function wrap(a){return (a+Math.PI)%tau+(a+Math.PI<0?tau:0)-Math.PI;}
function gauge(d,n,x){
 return Math.atan2(G.dot(d,G.cross(n,x)),G.dot(d,x));
}
function phase(x,c,which){
 const t=which===0?c.inner[0]:c.outer[0],R=G.add(G.mul(t.x,Math.cos(t.t0)),G.mul(G.cross(t.normal,t.x),Math.sin(t.t0)));
 return {outerX:gauge(x,c.normal,c.outer[0].x),innerX:gauge(x,c.normal,c.inner[0].x),
         planeX:gauge(x,c.normal,c.planeX),ringStart:gauge(x,c.normal,R)};
}
const out=[],counts={},signatures={},phaseMatches={};
const bump=(o,k,v=1)=>{o[k]=(o[k]??0)+v;};
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const S=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  const c=q.chart,f=S.faces[q.displayIndex];
  const v=Array.from({length:3},(_,i)=>G.sub(Array.from(f.vertices.slice(3*i,3*i+3)),q.source.center));
  const side=v.map(x=>Math.abs(G.norm(x)-q.source.inner)<Math.abs(G.norm(x)-q.source.outer)?0:1);
  const a=v.map(x=>gauge(x,c.normal,c.planeX)),step=tau/q.n;
  const to=(u,v)=>wrap(v-u)/step;
  const sig0=[side[0],side[1],side[2],Math.round(to(a[0],a[1])),Math.round(to(a[0],a[2]))].join(':');
  const start=phase(v[0],c,side[0]),base={};
  for(const [k,d]of Object.entries(start)){
   base[k]=d;
   if(Math.abs(d)<=angTol)bump(phaseMatches,k);
   if(Math.abs(wrap(d-Math.PI))<=angTol)bump(phaseMatches,k+':halfTurn');
   if(Math.abs(d/step-Math.round(d/step))<=angTol)bump(phaseMatches,k+':gridAligned');
  }
  bump(signatures,sig0);bump(counts,'sameRingGridChecked');
  out.push({file:h,code:q.code,stream:q.stream,owner:q.owner,slot:q.slot,face:q.face,displayIndex:q.displayIndex,
            at:q.at,n:q.n,signature:sig0,stepOffsets:[to(a[0],a[1]),to(a[0],a[2])],startRadians:base});
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,signatures,phaseMatches,out},null,1));
