'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,input,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),L=Math.hypot,T=1e-9;
const sub=(a,b)=>a.map((x,j)=>x-b[j]),add=(a,b)=>a.map((x,j)=>x+b[j]),mul=(a,t)=>a.map(x=>x*t);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const near=(a,b)=>L(...sub(a,b))<=T,unit=v=>mul(v,1/L(...v));
const counts={},seen=new Set(),want=new Map(),out=[];
const inc=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const x of JSON.parse(fs.readFileSync(input,'utf8'))){
 if(!want.has(x[0]))want.set(x[0],[]);
 want.get(x[0]).push(x);
}
function straight(part){
 if(part.error||topology(part).errors.length)return null;
 const g=build(part);
 return [...g.edges.values()].flatMap(e=>{
  let c=e.curve;
  while(c?.type==='trimmed')c=c.basis;
  if(c?.type!=='line'||!e.v)return [];
  const v=e.v.map(x=>g.vertices.get(x)?.p);
  if(v.length!==2||v.some(x=>!x)||near(v[0],v[1]))return [];
  return [[e.id,e.displayId,v]];
 });
}
function sameSegment(a,b){
 return near(a[0],b[0])&&near(a[1],b[1])||near(a[0],b[1])&&near(a[1],b[0]);
}
function sameLine(a,b){
 const u=unit(sub(a[1],a[0]));
 return b.every(q=>L(...cross(sub(q,a[0]),u))<=T);
}
for(const subdir of ['test files new','test files original','test files online']){
 const start=p.join(root,subdir);
 for(const rel of fs.readdirSync(start,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const f=fs.readFileSync(p.join(start,rel)),digest=hash(f);
  if(!want.has(digest)||seen.has(digest))continue;seen.add(digest);
  const all=streams(f),cache=new Map();
  for(const [_,i,c,name,at,q] of want.get(digest)){
   const bytes=Buffer.from(all[name]), n=name.replace(/-ResolvedFeatures$/,'-Partition');
   const embedded=Buffer.concat(q.chunks.map(([a,b])=>z.inflateSync(bytes.subarray(a+8,b))));
   if(hash(embedded)!==q.digest)throw Error('incorrect extracted section');
   const E=straight(xt.parse(embedded,true));
   if(!E||E.length!==1){inc('notOneBoundedLine');continue;}
   inc('boundedLineWire');
   // Offsets are relative to the start of the verified native frame.
   const wire=E[0][2],length=bytes.readDoubleLE(q.start-63);
   const anchor=[0,1,2].map(j=>bytes.readDoubleLE(q.start-55+j*8));
   const direction=[0,1,2].map(j=>bytes.readDoubleLE(q.start-31+j*8));
   const size=bytes.readUInt32LE(q.start-5),flag=bytes[q.start-1];
   inc('sizePlusOne',size===q.end-q.start+1&&flag===0);
   inc('anchorXMatchesWire',Math.abs(anchor[0]-wire[0][0])<=T);
   inc('terminalXMatchesWire',Math.abs(anchor[0]+length*direction[0]-wire[1][0])<=T);
   inc('wireEndpointDirectionMatches',near(direction,unit(sub(wire[1],wire[0]))));
   const good=Math.abs(length-L(...sub(wire[1],wire[0])))<=T&&Math.abs(L(...direction)-1)<=1e-12;
   inc('lengthAndUnitDirectionMatch',good);
   const wrong=bytes.readDoubleLE(q.start-61);
   inc('lengthShiftedTwoBytes',Math.abs(wrong-L(...sub(wire[1],wire[0])))<=T);
   if(process.env.WORLD_ANCHOR==='1'&&!good){
    inc('savedLengthOrDirectionDisagrees');
    out.push([digest.slice(0,8),i,c,at,q.start,q.end,length,L(...sub(wire[1],wire[0]))]);
    continue;
   }
   const e=process.env.WORLD_ANCHOR==='1'?[anchor,add(anchor,mul(direction,length))]:wire;
   const w=unit(sub(e[1],e[0]));
   const axis=Math.abs(w[0])<0.5?[1,0,0]:[0,1,0];
   const shifted=e.map(v=>add(v,mul(unit(cross(w,axis)),1e-6)));
   if(!cache.has(n)){
    const states=[],sec=sections(all[n],0).out;
    for(const [j,b] of sec.entries()){
     if(b.kind!=='partition')continue;
     const base={bytes:Buffer.from(b.body),parsed:xt.parse(b.body,true)};
     if(base.parsed.error)continue;
     function save(stage,s){
      const E=straight(s);
      if(E)states.push([stage===null?'final':stage.header[4]?'fork':'history',stage?.id??null,E]);
     }
     save(null,base.parsed);
     if(sec[j+1]?.kind==='deltas'){
      const R=delta(Buffer.from(sec[j+1].body),base,xt,(stage,live)=>save(stage,{...base.parsed,nodes:[...live.values()]}));
      if(R.error||Object.keys(R.mismatch??{}).length)throw Error('unverified native delta');
     }
    }
    cache.set(n,states);
   }
   const matches=[];
   for(const [mode,stage,A] of cache.get(n)){
    const same=A.filter(x=>sameSegment(e,x[2])).map(x=>x.slice(0,2));
    const line=A.filter(x=>sameLine(e,x[2])).map(x=>x.slice(0,2));
    const control=A.filter(x=>sameSegment(shifted,x[2])).map(x=>x.slice(0,2));
    if(line.length||control.length)matches.push([mode,stage,same,line,control]);
   }
   const past=matches.some(x=>x[0]!=='final'&&x[2].length);
   const last=matches.some(x=>x[0]==='final'&&x[2].length);
   inc('sameTrim',past||last);inc('earlierOnly',past&&!last);inc('final',last);inc('historical',past);
   inc('unboundedOnly',!past&&!last&&matches.some(x=>x[3].length));
   inc('shiftControl',matches.some(x=>x[4].length));
   out.push([digest.slice(0,8),i,c,at,q.start,q.end,size,flag,matches,wire,anchor,direction,length]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
