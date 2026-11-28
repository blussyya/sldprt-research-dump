// NOTE: superseded by c1d_replay.js. The "u x1000" control here makes |Su| smaller, not larger (a negative control); c1d adds the /1000 one.
// Claim 1: replay the seeded feet on B-surface 15500 recorded by c1a under the old (894360c) and new
// (ab2214a) bsplineNewton. Count how many plain feet return null (caller then grid-searches), how close
// they got in space before giving up, and whether the new early stop gives the same foot as the grid.
// Control: the same surface with u rescaled x1000 (|Su| 1.5 m per unit): the old test should then pass.
const {load,FACE}=require('./lib');const evalx=require('./evalx');
const SP=require('path').join(__dirname,'data');
const rec=JSON.parse(require('fs').readFileSync(process.argv[2]||SP+'/c1_new.json','utf8')).rec;
const Gold=evalx('conv-894360c'),Gnew=evalx('conv-ab2214a');
const {M}=load(FACE,'conv-ab2214a');
let sp=M.faces.find(f=>f.id===13093).surface.spine;if(sp.type==='trimmed')sp=sp.basis;
let sp2=sp.surfaces.find(s=>s.type==='blend').spine;if(sp2.type==='trimmed')sp2=sp2.basis;
const S=sp2.surfaces.find(s=>s.type==='bspline');
const scaled={...S,ku:S.ku.map(x=>x*1000)};
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
function run(label,Surf,nearMap){
  let nOld=0,nNew=0,maxFootDiff=0,maxGapOld=0,gridMs=0,newtMsOld=0,newtMsNew=0,bothNull=0,dGrid=0;
  for(const c of rec){const near=nearMap(c.near);
    let t=process.hrtime.bigint();const o=Gold.bsplineNewton(Surf,c.p,near.u,near.v);newtMsOld+=Number(process.hrtime.bigint()-t)/1e6;
    t=process.hrtime.bigint();const n=Gnew.bsplineNewton(Surf,c.p,near.u,near.v);newtMsNew+=Number(process.hrtime.bigint()-t)/1e6;
    if(!o)nOld++;if(!n)nNew++;if(!o&&!n)bothNull++;
    if(n){const fn=Gnew.bsplineSurface(Surf,n.u,n.v).p;
      if(o){maxFootDiff=Math.max(maxFootDiff,dist(fn,Gnew.bsplineSurface(Surf,o.u,o.v).p));}
      else{t=process.hrtime.bigint();const g=Gold.bsplineProject(Surf,c.p);gridMs+=Number(process.hrtime.bigint()-t)/1e6;
        dGrid=Math.max(dGrid,dist(fn,Gold.bsplineSurface(Surf,g.u,g.v).p));}}}
  console.log(label,'calls',rec.length,'old null',nOld,'new null',nNew,'both null',bothNull,
    '| max |foot new - foot old| (both settled)',maxFootDiff.toExponential(2),'| max |foot new - old grid foot| where old null',dGrid.toExponential(2),
    '| ms: old newton',newtMsOld.toFixed(0),'new newton',newtMsNew.toFixed(0),'old grid fallback',gridMs.toFixed(0));
}
run('15500 as is:',S,n=>n);
run('control, u x1000:',scaled,n=>({u:n.u*1000,v:n.v}));
// trace one old failure: distance to the foot per iteration (re-implemented old loop, same formulas)
const c=rec.find(c=>!Gold.bsplineNewton(S,c.p,c.near.u,c.near.v));
if(c){let u=c.near.u,v=c.near.v;const rows=[];
  for(let it=0;it<30;it++){const e=Gold.bsplineSurface(S,u,v),r=[c.p[0]-e.p[0],c.p[1]-e.p[1],c.p[2]-e.p[2]];
    const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],a=dot(e.du,e.du),b=dot(e.du,e.dv),cc=dot(e.dv,e.dv),det=a*cc-b*b,x=dot(r,e.du),y=dot(r,e.dv),su=(cc*x-b*y)/det,sv=(a*y-b*x)/det;
    const step=Math.hypot(...[0,1,2].map(k=>e.du[k]*su+e.dv[k]*sv));rows.push(it+': |p-S| '+Math.hypot(...r).toExponential(3)+' su '+su.toExponential(2)+' sv '+sv.toExponential(2)+' step m '+step.toExponential(2));
    u=Math.min(S.ku[S.ctrl.length],Math.max(S.ku[S.du],u+su));v=Math.min(S.kv[S.ctrl[0].length],Math.max(S.kv[S.dv],v+sv));}
  console.log('one old failure, u',c.near.u,'v',c.near.v);console.log(rows.filter((_,i)=>i<6||i>26).join('\n'));}
