// EXP-123: compare two profile.js outputs of the same part, per face and per edge: the calls whose
// error or time differs most. A face or edge fitted more than once (a fallback) is kept at its worst
// error and its total time. usage: node profdiff.js <a.jsonl> <b.jsonl>
const fs=require('fs');
const load=f=>{const m={face:new Map(),edge:new Map()};let done=null;
  for(const l of fs.readFileSync(f,'utf8').split('\n')){let x;try{x=JSON.parse(l);}catch(e){continue;}
    if(x.done){done=x;continue;}if(!m[x.kind])continue;const o=m[x.kind].get(x.id)||{ms:0,error:0,n:0};
    o.ms+=x.ms;o.n++;o.error=Math.max(o.error,x.error||0);m[x.kind].set(x.id,o);}return {m,done};};
const A=load(process.argv[2]),B=load(process.argv[3]);
for(const k of ['face','edge']){const rows=[];
  for(const [id,b] of B.m[k]){const a=A.m[k].get(id);rows.push({id,a,b});}
  console.log(`\n${k}s: ${A.m[k].size} and ${B.m[k].size}; total ${(([...A.m[k].values()].reduce((s,o)=>s+o.ms,0))/1000).toFixed(0)} s and ${(([...B.m[k].values()].reduce((s,o)=>s+o.ms,0))/1000).toFixed(0)} s`);
  const fmt=o=>o?`${(o.ms/1000).toFixed(1)} s ${o.error.toExponential(2)}${o.n>1?' x'+o.n:''}`:'-';
  console.log('worst error in b:');for(const r of rows.sort((x,y)=>y.b.error-x.b.error).slice(0,8))console.log(' ',r.id,fmt(r.a),'|',fmt(r.b));
  console.log('error grew most (b/a, over 1e-8):');for(const r of rows.filter(r=>r.a&&r.b.error>1e-8).sort((x,y)=>y.b.error/Math.max(y.a.error,1e-12)-x.b.error/Math.max(x.a.error,1e-12)).slice(0,8))console.log(' ',r.id,fmt(r.a),'|',fmt(r.b));
  console.log('time grew most:');for(const r of rows.filter(r=>r.a).sort((x,y)=>(y.b.ms-y.a.ms)-(x.b.ms-x.a.ms)).slice(0,10))console.log(' ',r.id,fmt(r.a),'|',fmt(r.b));}
console.log('\ndone a',JSON.stringify(A.done));console.log('done b',JSON.stringify(B.done));
