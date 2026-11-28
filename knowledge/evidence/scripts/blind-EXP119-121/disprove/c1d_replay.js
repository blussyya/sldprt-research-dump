// Claim 1, second pass. Replays the 4000 seeded feet on B-surface 15500 recorded by c1a (ab2214a run):
//  (1) plain bsplineNewton old vs new, on 15500 and on two reparameterised copies (same geometry):
//      u knots /1000 (|Su| 1.5 m per unit: the old parameter test should pass) and x1000 (|Su| 1.5e-6 m:
//      should fail more). Positive and negative control for the "short u direction" explanation.
//  (2) the whole surfaceInverse (what fit.js calls) old vs new: time and the foot it returns.
//  (3) the old failures: is the foot inside the knot range or at its edge, and how far is p from it.
const evalx=require('./evalx');
const SP=require('path').join(__dirname,'data');
const rec=JSON.parse(require('fs').readFileSync(SP+'/c1_new.json','utf8')).rec;
const Gold=evalx('conv-894360c'),Gnew=evalx('conv-ab2214a');
const {load,FACE}=require('./lib');const {M}=load(FACE,'conv-ab2214a');
let sp=M.faces.find(f=>f.id===13093).surface.spine;if(sp.type==='trimmed')sp=sp.basis;
let sp2=sp.surfaces.find(s=>s.type==='blend').spine;if(sp2.type==='trimmed')sp2=sp2.basis;
const S=sp2.surfaces.find(s=>s.type==='bspline');
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
for(const [label,k] of [['15500 as stored',1],['control: u knots /1000',1e-3],['control: u knots x1000',1e3]]){
  const Sx={...S,ku:S.ku.map(x=>x*k)};let o=0,n=0;
  for(const c of rec){if(!Gold.bsplineNewton(Sx,c.p,c.near.u*k,c.near.v))o++;if(!Gnew.bsplineNewton(Sx,c.p,c.near.u*k,c.near.v))n++;}
  console.log(label,': plain Newton null, old',o,'new',n,'of',rec.length);}
// (2) whole surfaceInverse
let tO=0,tN=0,dmax=0,dpar=0;
for(const c of rec){let t=process.hrtime.bigint();const a=Gold.surfaceInverse(S,c.p,c.near);tO+=Number(process.hrtime.bigint()-t);
  t=process.hrtime.bigint();const b=Gnew.surfaceInverse(S,c.p,c.near);tN+=Number(process.hrtime.bigint()-t);
  dmax=Math.max(dmax,dist(Gnew.surfaceEval(S,a.u,a.v).p,Gnew.surfaceEval(S,b.u,b.v).p));}
console.log('surfaceInverse on the 4000 calls: old ms',(tO/1e6).toFixed(0),'new ms',(tN/1e6).toFixed(0),'ratio',(tO/tN).toFixed(2),'| max distance between the two feet',dmax.toExponential(2),'m');
// (3) old failures
const u0=S.ku[S.du],u1=S.ku[S.ctrl.length];let inside=0,edge=0,outSeed=0;const dps=[];
for(const c of rec){if(Gold.bsplineNewton(S,c.p,c.near.u,c.near.v))continue;const f=Gnew.surfaceInverse(S,c.p,c.near);
  if(c.near.u<u0||c.near.u>u1)outSeed++;if(f.u>u0&&f.u<u1)inside++;else edge++;dps.push(dist(c.p,Gnew.surfaceEval(S,f.u,f.v).p));}
dps.sort((a,b)=>a-b);
console.log('old failures:',dps.length,'| final foot inside knot range',inside,'at/past edge',edge,'| seed outside range',outSeed,'| |p - foot| min/median/max',dps[0].toExponential(1),dps[dps.length>>1].toExponential(1),dps[dps.length-1].toExponential(1));
