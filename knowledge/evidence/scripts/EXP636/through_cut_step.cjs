'use strict';
// EXP-636. Check cut directions against paired STEP without the display mesh.
const fs=require('node:fs'), path=require('node:path'), {createHash}=require('node:crypto');
const [cfile,src,root,listed,steps]=process.argv.slice(2).map(x=>path.resolve(x));
const {readBrep}=require(path.join(src,'src/step/read.js'));
const rows=JSON.parse(fs.readFileSync(cfile,'utf8')).rows;
const files = new Map(), want=new Set(rows.map(r=>r[0])), stats={}, out=[], verified=[];
const add=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
if(!listed.endsWith('/-')){
 for(const ln of fs.readFileSync(listed,'utf8').trim().split('\n')){
  const vals=ln.split('\t');
  if(want.has(vals[3]))files.set(vals[3],path.join(steps,vals[1].replace(/\.sldprt$/i,'.step')));
 }
}else{
 for(const folder of ['test files new','test files online','test files original']){
  const base=path.join(root,folder);
  for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
   const file=path.join(base,rel),hash=createHash('sha256').update(fs.readFileSync(file)).digest('hex');
   if(want.has(hash))files.set(hash,file.replace(/[^/\\]+$/,'model.step'));
  }
 }
}
const norm=a=>Math.hypot(...a), diff=(a,b)=>a.map((v,i)=>v-b[i]), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const transverse=(p,n)=>p.map((x,i)=>x-dot(p,n)*n[i]);
const T=1e-9,A=1e-11, sameAxis=(n,s)=>Math.abs(Math.abs(dot(n,s))-1)<=A;

function boreSide(M,[c,n,r]){
 const directions=new Set();
 const expected=transverse(c,n);
 let positive=[], negative=[], cn=0;
 for(const f of M.faces){
  const q=f.surface;
  if(q.type!=='cylinder'||Math.abs(q.r-r)>T||!sameAxis(n,q.a)||norm(diff(transverse(q.p,n),expected))>T)continue;
  cn++;
  const shared=new Set(f.loops.flatMap(l=>l.coedges.map(k=>k.edge)));
  const ends=[];
  for(const g of M.faces){
   if(g.surface.type!=='plane'||!sameAxis(n,g.surface.n))continue;
   const p=g.surface.p;
   if(!g.loops.some(l=>!l.outer&&l.coedges.some(({edge})=>{
    const e=M.edges.get(edge)?.curve;
    return shared.has(edge)&&e?.type==='circle'&&Math.abs(e.r-r)<=T&&sameAxis(n,e.n);
   })))continue;
   const s=dot(diff(p,c),n);
   if(!ends.some(v=>Math.abs(v-s)<=T))ends.push(s);
  }
  if(ends.length!==2)continue;
  ends.sort((a,b)=>a-b);
  if(Math.abs(ends[0])<=T&&ends[1]>T){directions.add(1);positive.push(ends[1]);}
  if(Math.abs(ends[1])<=T&&ends[0]<-T){directions.add(0);negative.push(-ends[0]);}
 }
 const lengths=[...positive,...negative].reduce((a,v)=>(a.some(x=>Math.abs(x-v)<=T)||a.push(v),a),[]);
 return {side:directions.size===1&&lengths.length===1?[...directions][0]:null,cn,ambiguous:directions.size>1||lengths.length>1};
}

for(const [d,i,code,node,scope,inst,saved,pose,where,profiles] of rows){
 const filename=files.get(d);
 add('candidates');
 if(!filename||!fs.existsSync(filename)){add('missingPairedStep');continue;}
 let m;
 try{m=readBrep(fs.readFileSync(filename,'utf8'));}
 catch{add('stepOutsideReader');continue;}
 add('stepCandidates');
 let agree=0,contradict=0,noAxis=0,ambiguous=0,noPlane=0,shift=0,rad=0;
 for(const c of profiles){
  const result=boreSide(m,c);
  if(result.ambiguous)ambiguous++;
  else if(!result.cn)noAxis++;
  else if(result.side===null)noPlane++;
  else if(result.side===saved)agree++;
  else contradict++;
  const [p,n,r]=c, j=n.findIndex(x=>Math.abs(x)<.6), axis=[0,0,0];
  axis[j]=1;
  const off=transverse(axis,n);
  const changed=p.map((x,i)=>x+off[i]*1e-7/norm(off));
  shift+=boreSide(m,[changed,n,r]).side!==null;
  rad+=boreSide(m,[p,n,r*1.001]).side!==null;
 }
 add('profileCirclesCompared',profiles.length);
 add('matchingDirection',agree);add('contradictoryDirection',contradict);
 add('noCylinderAxis',noAxis);add('ambiguousBore',ambiguous);add('noUniqueEntryPlane',noPlane);
 add('shiftedCenterMatches',shift);add('perturbedRadiusMatches',rad);
 const one=agree===profiles.length;
 if(one){
  add('wholeFeatureMatches');
  verified.push([d.slice(0,8),i,inst+10,inst+14,node,scope,pose,where,saved,agree]);
  add('direction'+saved,agree);
 }
 out.push([d.slice(0,8),i,code,where,saved,profiles.length,agree,contradict,noAxis,noPlane,ambiguous,shift,rad]);
}
console.log(JSON.stringify({stats,rows:out.sort(),verified:verified.sort()},null,2));
