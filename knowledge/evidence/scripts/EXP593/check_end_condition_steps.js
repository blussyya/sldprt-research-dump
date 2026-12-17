'use strict';
const fs=require('node:fs'), path=require('node:path');
const [candidates, listing, steps, converter]=process.argv.slice(2);
const {readBrep}=require(path.join(path.resolve(converter),'src/step/read.js'));
const cases=JSON.parse(fs.readFileSync(candidates,'utf8'));
const names=new Map(fs.readFileSync(listing,'utf8').split('\n').filter(Boolean).map(x=>{
  const p=x.split('\t');
  return [p[3],p[1].replace(/\.sldprt$/i,'.step')];
}));
const T=1e-9, A=1e-10; // metres, then dot-product tolerance
const counts={}, maxima={}, rows=[], seen=new Set();
const inc=(key,n=1)=>counts[key]=(counts[key]??0)+n;
const dot=(u,v)=>u.reduce((s,x,j)=>s+x*v[j],0);
function error(name,value){ maxima[name]=Math.max(maxima[name]??0,value); }

for(const [short,sha,code,stream,off,mode,pose,plane,origin,n,params,baseline] of cases.rows){
  if(seen.has(sha))continue;
  seen.add(sha);
  inc('candidates'+mode);
  const name=names.get(sha);
  const step=name&&path.join(steps,name);
  if(!step||!fs.existsSync(step)){inc('noStep'+mode);continue;}
  let model;
  try{model=readBrep(fs.readFileSync(step,'utf8'));}
  catch{inc('notReadable'+mode);continue;}
  if(Math.abs(Math.hypot(...n)-1)>A){inc('nonUnitNormal'+mode);continue;}
  const rel=p=>dot(p,n)-dot(origin,n);
  const caps=[];
  const other=model.faces.some(({surface:s})=>{
    if(s.type==='plane'){
      const m=Math.abs(dot(s.n,n));
      if(Math.abs(m-1)<A){caps.push(rel(s.p));return false;}
      return m>A;
    }
    return !['cylinder','cone'].includes(s.type)||Math.abs(Math.abs(dot(s.a,n))-1)>A;
  });
  if(other){inc('nonAxialSideFace'+mode);continue;}
  caps.sort((a,b)=>a-b);
  const unique=caps.filter((v,j)=>!j||v-caps[j-1]>T);
  if(unique.length!==2){inc('otherCapCount'+mode);continue;}
  const [lo,hi]=unique;
  const span=hi-lo, center=Math.abs((lo+hi)/2), flush=Math.min(Math.abs(lo),Math.abs(hi));
  if(span<=T){inc('zeroSpan'+mode);continue;}
  if([...model.vertices.values()].some(v=>Math.min(Math.abs(rel(v.p)-lo),Math.abs(rel(v.p)-hi))>T)){
    inc('otherVertexLevel'+mode);
    continue;
  }
  inc('prismatic'+mode);
  inc('baselineFromEnd'+mode,baseline?1:0);
  inc('centered'+mode,center<=T?1:0);
  inc('flush'+mode,flush<=T?1:0);
  error('expectedPlacementResidualMetres'+mode,mode===6?center:flush);
  const values=params.length===1?params[0]:[];
  inc('oneDepthParameter'+mode,params.length===1?1:0);
  const fit=values.filter(([,shift,v])=>(shift===0||shift===4||shift===8)&&Math.abs(v-span)<=T);
  inc('oneFullDepthFit'+mode,fit.length===1?1:0);
  if(fit.length===1){
    const [p,,v]=fit[0];
    error('depthResidualMetres'+mode,Math.abs(v-span));
    inc('halfDepthAlsoFits'+mode,Math.abs(v/2-span)<=T?1:0);
    inc('doubleDepthAlsoFits'+mode,Math.abs(v*2-span)<=T?1:0);
    for(const offset of [-2,2]){
      inc('depthAt'+offset+'Mode'+mode,values.some(([p0,,v0])=>p0===p+offset&&Math.abs(v0-span)<=T)?1:0);
    }
    rows.push([short,stream,code,off,mode,pose,plane,p]);
  }
}
console.log(JSON.stringify({selection:cases.counts,counts,maxima,checked:rows.sort()},null,2));
