'use strict';
const fs=require('node:fs'), path=require('node:path');
const [candidates, listing, steps, converter]=process.argv.slice(2);
const {readBrep}=require(path.join(path.resolve(converter),'src/step/read.js'));
const study=JSON.parse(fs.readFileSync(candidates,'utf8'));
const names=new Map(fs.readFileSync(listing,'utf8').split('\n').filter(Boolean).map(x=>{
  const p=x.split('\t');
  return [p[3],p[1].replace(/\.sldprt$/i,'.step')];
}));
const T=1e-9, A=1e-10;
const stats={}, rows=[], seen=new Set(), byCode={};
const dot=(x,y)=>x.reduce((s,v,j)=>s+v*y[j],0);
const add=(key,n=1)=>stats[key]=(stats[key]??0)+n;
for(const [short,sha,code,stream,off,,pose,plane,origin,normal,params,,words] of study.rows){
  if(seen.has(sha))continue;
  seen.add(sha);
  add('candidate');
  const name=names.get(sha), step=name&&path.join(steps,name);
  if(!step||!fs.existsSync(step)){add('noStep');continue;}
  let shape;
  try{shape=readBrep(fs.readFileSync(step,'utf8'));}
  catch{add('parseFailed');continue;}
  if(Math.abs(Math.hypot(...normal)-1)>A){add('notUnitNormal');continue;}
  const project=p=>dot(p,normal)-dot(origin,normal);
  const caps=[];
  const unsupported=shape.faces.some(({surface:s})=>{
    if(s.type==='plane'){
      const axis=Math.abs(dot(s.n,normal));
      if(Math.abs(axis-1)<=A){caps.push(project(s.p));return false;}
      return axis>A;
    }
    return !['cylinder','cone'].includes(s.type)||Math.abs(Math.abs(dot(s.a,normal))-1)>A;
  });
  if(unsupported){add('unsupportedSide');continue;}
  caps.sort((a,b)=>a-b);
  const unique=caps.filter((x,j)=>!j||x-caps[j-1]>T);
  if(unique.length!==2){add('otherCapCount');continue;}
  const [lo,hi]=unique;
  if([...shape.vertices.values()].some(({p})=>Math.min(Math.abs(project(p)-lo),Math.abs(project(p)-hi))>T)){
    add('otherVertexLevel');continue;
  }
  const span=hi-lo;
  if(span<=T){add('noSpan');continue;}
  const direction=Math.abs(lo)<=T?0:Math.abs(hi)<=T?1:null;
  if(direction===null){add('notOnPlane');continue;}
  const full=params[0].filter(([,shift,v])=>[0,4,8].includes(shift)&&Math.abs(v-span)<=T);
  if(full.length!==1){add('noUniqueDepth');continue;}
  add('directionChecked');
  add('capOn'+(direction===0?'Positive':'Negative'));
  add('directionAt10Matches',words[1]===direction?1:0);
  add('directionAt08Matches',words[0]===direction?1:0);
  add('directionAt12Matches',words[2]===direction?1:0);
  add('oppositeDirectionMatches',1-words[1]===direction?1:0);
  const codeStats=byCode[code]??={positive:0,negative:0,checked:0};
  codeStats.checked++;
  codeStats[direction===0?'positive':'negative']++;
  rows.push([short,stream,code,off,off+10,direction,words[1],pose,plane]);
}
console.log(JSON.stringify({stats,byCode,rows:rows.sort()},null,2));
