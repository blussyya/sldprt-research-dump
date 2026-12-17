'use strict';
// EXP-649. Compare the short and alternate distance point positions in both directions.
// EXP-647. Check the cap-point offsets in independent paired STEP parts.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [allCandidates,listed,parts,maps,steps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {readBrep}=require(p.join(reader,'src/step/read.js'));
const {streams}=require(p.join(reader,'src/parasolid/partition.js'));
const files=new Map(fs.readFileSync(listed,'utf8').trim().split('\n').map(x=>x.split('\t')).map(a=>[a[3],a[1]]));
const rows=[],stat={},mode={},codes={};
const tag=Buffer.from("ffff010010006d6f44696d546f6c6572616e63655f63","hex");
const empty=Buffer.from("fffeff00","hex");
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), diff=(a,b)=>a.map((x,j)=>x-b[j]);
const tol=1e-9,A=1e-11,add=(o,k,n=1)=>{o[k]=(o[k]??0)+n};
for(const [d,sha,code,stream,header,cond,profile,plane,origin,n,params,..._] of JSON.parse(fs.readFileSync(allCandidates,'utf8')).rows){
 const name=files.get(sha);
 if(!name||Math.abs(Math.hypot(...n)-1)>A)continue;
 const part=p.join(parts,name), step=p.join(steps,name.replace(/\.sldprt$/i,'.step'));
 if(!fs.existsSync(part)||!fs.existsSync(step))continue;
 let M;
 try{M=readBrep(fs.readFileSync(step,'utf8'));}
 catch{continue;}
 const project=x=>dot(diff(x,origin),n), caps=[];
 const invalid=M.faces.some(({surface:s})=>{
  if(s.type==='plane'){
   const align=Math.abs(dot(s.n,n));
   if(Math.abs(align-1)<=A){caps.push(project(s.p));return false;}
   return align>A;
  }
  return !['cylinder','cone'].includes(s.type)||Math.abs(Math.abs(dot(s.a,n))-1)>A;
 });
 if(invalid)continue;
 caps.sort((a,b)=>a-b);
 const levels=caps.filter((v,j)=>j===0||v-caps[j-1]>tol);
 if(levels.length!==2||[...M.vertices.values()].some(({p})=>Math.min(...levels.map(x=>Math.abs(project(p)-x)))>tol))continue;
 const span=levels[1]-levels[0];
 if(!(span>tol))continue;
 const vals=params.length===1?params[0].filter(([,s,v])=>[0,4,8].includes(s)&&Math.abs(v-span)<=tol):[];
 if(vals.length!==1)continue;
 const [at,shift,value]=vals[0];
 const bytes=fs.readFileSync(part);
 if(createHash('sha256').update(bytes).digest('hex')!==sha)continue;
 const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 const s0=index.streams.find(s=>s.id===stream);
 if(!s0||s0.type!=='Config-N-ResolvedFeatures')continue;
 const b=Buffer.from(streams(bytes)[s0.name]);
 const base=at+8;
 if(base+202>b.length)continue;
 add(stat,'independentCapAndScalar');
 const c=codes[code]??={}; add(c,'checked');
 const hits=[];
 const expect=code<10000?21:23;
 const literal=b.subarray(base+1,base+1+tag.length).equals(tag);
 const body=base+1+tag.length;
 const validTolerance=literal&&code>=10000&&b.readDoubleLE(body+33)===1&&
       b.readDoubleLE(body+71)===1&&[49,53,93,97,101].every(k=>b.subarray(body+k,body+k+4).equals(empty));
 const predicted=expect+(validTolerance?tag.length+107:0);
 add(stat,'literalTolerance',Number(literal));add(stat,'validatedToleranceBody',Number(validTolerance));
 const neg=new Set();
 for(const off of [expect,152,predicted-2,predicted+2]){

  const start=base+off;
  const x=[0,8,16].map(k=>b.readDoubleLE(start+k));
  const y=[0,8,16].map(k=>b.readDoubleLE(start+24+k));
  if(!x.every(Number.isFinite)||!y.every(Number.isFinite))continue;
  const dx=diff(y,x),v=dot(dx,n),lat=Math.hypot(...dx.map((x,i)=>x-v*n[i]));
  const forward=Math.abs(v-span)<=tol&&Math.abs(levels[0]-project(x))<=tol&&Math.abs(levels[1]-project(y))<=tol;
  const reverse=Math.abs(v+span)<=tol&&Math.abs(levels[1]-project(x))<=tol&&Math.abs(levels[0]-project(y))<=tol;
  if(lat>tol||!forward&&!reverse)continue;
  if(off!==expect&&off!==152){neg.add(off-predicted);continue;}
  hits.push([off,forward?'lowToHigh':'highToLow']);add(c,'offset'+off);

 }
 add(stat,'uniquePointPair',Number(hits.length===1));
 add(stat,'noPointPair',Number(!hits.length));
 add(stat,'manyPointPairs',Number(hits.length>1));
 if(hits.length===1){
  add(mode,cond+':'+hits[0]);
  add(stat,'shortReleaseOffset',Number(hits[0][0]===expect));
  add(stat,'predictedByTolerance',Number(hits[0][0]===predicted));
  add(stat,'ignoringToleranceStillMatches',Number(literal&&hits[0][0]===expect));
  add(stat,'offset152',Number(hits[0][0]===152));
  add(stat,'pointPairShiftMinusTwo',Number(neg.has(-2)));
  add(stat,'pointPairShiftPlusTwo',Number(neg.has(2)));
  add(stat,'negativeBlindCase',Number(cond===0&&levels[0]<-tol&&Math.abs(levels[1])<=tol));
 }
 rows.push([d,stream,code,base,cond,levels[0]<-tol&&Math.abs(levels[1])<=tol,at,shift,hits,literal,validTolerance,predicted]);
}
console.log(JSON.stringify({stat,codes,mode,rows:rows.sort()},null,2));
