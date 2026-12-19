'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scope]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,sub,cross,norm}=require(reader+'/src/geom/eval');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync},W=new Map(),rows=[],counts={};
const E=1e-9,bump=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(scope,'utf8'))){
 const [h,i]=q;
 if(!W.has(h))W.set(h,new Map());
 if(!W.get(h).has(i))W.get(h).set(i,[]);
 W.get(h).get(i).push(q);
}
const curve=q=>q?.type==='trimmed'?curve(q.basis):q;
function geometry(model){
 return {
   edges:[...model.edges.values()].map(q=>[q.id,curve(q.curve)]).filter(x=>x[1]?.type==='circle'),
   faces:model.faces.filter(q=>q.surface?.type==='cylinder').map(q=>[q.id,q.surface]),
 };
}
function read(q,pv,states){
 const [h,i,code,at,end,owner,slot,role,c,d,[start,stop,centre],normal]=q;
 if(role!=='center'||norm(sub(c,centre))>E)throw Error('not a center');
 const r=d/(2*Math.sqrt(2)),sr=norm(sub(start,centre));
 if(!(r>0)||Math.abs(r-sr)>E)throw Error('bad matching radius');
 const groups=[],radial=norm(sub(start,centre));
 const v=sub(start,centre).map(x=>x/radial);
 const wrongR=r+1e-6,wrongC=c.map((x,i)=>x+v[i]*1e-6);
 for(const [part,g,native]of states){
   const circles=native.edges.filter(([,p])=>Math.abs(r-p.r)<=E&&norm(sub(p.c,c))<=E&&norm(cross(normal,p.n))<=1e-12);
   const cylinders=native.faces.filter(([,p])=>Math.abs(r-p.r)<=E&&norm(cross(p.a,sub(c,p.p)))<=E&&norm(cross(normal,p.a))<=1e-12);
   const neg=[native.edges.filter(([,p])=>Math.abs(wrongR-p.r)<=E&&norm(sub(p.c,c))<=E).length,
              native.edges.filter(([,p])=>Math.abs(r-p.r)<=E&&norm(sub(p.c,wrongC))<=E).length];
   if(circles.length||cylinders.length||neg.some(Boolean))groups.push({part,group:g,
     circles:circles.map(([id,p])=>[id,Math.abs(r-p.r),norm(sub(p.c,c)),norm(cross(normal,p.n))]),
     cylinders:cylinders.map(([id,p])=>[id,Math.abs(r-p.r),norm(cross(p.a,sub(c,p.p))),norm(cross(normal,p.a))]),controls:neg});
 }
 bump('records');bump('withPartition',+Boolean(states.length));
 bump('circleRecords',+groups.some(q=>q.circles.length));
 bump('cylinderRecords',+groups.some(q=>q.cylinders.length));
 bump('uniquePrimaryCircle',+(groups.filter(q=>q.group===null).flatMap(q=>q.circles).length===1));
 bump('shifted',groups.flatMap(q=>q.controls).reduce((a,b)=>a+b,0));
 return {file:h.slice(0,8),stream:i,code,at,end,owner,slot,nativeStates:states.length,groups};
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex');
 const targets=W.get(h);if(!targets)continue;W.delete(h);
 const M=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
 for(const [i,Q]of targets){
  const name=M.streams.find(s=>s.id===i).name.replace(/-ResolvedFeatures$/,'-Partition');
  const bytes=S[name]??S[name.split('/').at(-1)],states=[];
  if(bytes){
   const sections=P.sections(bytes,0,codec).out;
   for(const [j,s]of sections.entries()){
    if(s.kind!=='partition')continue;
    const src=Buffer.from(s.body),parsed=XT.parse(src,true);
    if(parsed.error)continue;
    states.push([j,null,geometry(build(parsed))]);
    if(sections[j+1]?.kind!=='deltas')continue;
    const temp=[];
    const check=delta(Buffer.from(sections[j+1].body),{bytes:src,parsed},XT,(g,V)=>
      temp.push([j,g.id,geometry(build({...parsed,nodes:[...V.values()]}))]));
    if(!check.error&&!Object.keys(check.mismatch??{}).length)states.push(...temp);
   }
  }
  rows.push(...Q.map(q=>read(q,name,states)));
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
