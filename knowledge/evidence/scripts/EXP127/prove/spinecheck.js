// The converter's fitted spine (saved by fitdump.js) near its T end: does it double back, and how
// far is it from the two offsets (exact spine: both distances r)? Own curve evaluator and feet.
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const FACE=+process.argv[2],f=JSON.parse(fs.readFileSync(process.argv[3]));
const X=E.setup(FACE),sp=X.spine,Tp=sp.start.p,c=f.spine.curve;
// de Boor for the curve (own), derivative by central difference
function cpt(t){const p=c.degree,U=c.knots,n=c.ctrl.length;const k=L.findSpan(n,p,U,t),{N}=L.ders1(k,t,p,U);let P=[0,0,0],W=0;
  for(let j=0;j<=p;j++){const i=k-p+j,w=c.weights?c.weights[i]:1;P=L.add(P,L.mul(c.ctrl[i],N[j]*w));W+=N[j]*w;}return L.mul(P,1/W);}
const G=require('/home/user/solidworks-converters/src/geom/eval');
let md=0;for(let k=0;k<200;k++){const t=Math.random();md=Math.max(md,L.dist(cpt(t),G.bsplineCurve(c,t).p));}
console.log('fitted spine: degree',c.degree,'ctrl',c.ctrl.length,'own vs converter curve evaluator max diff',md.toExponential(2));
console.log('fitted spine start - T point:',L.dist(cpt(c.knots[0]),Tp).toExponential(3),'m; converter spine fit error',f.spine.error);
const kn=[...new Set(c.knots)];console.log('first knots',kn.slice(0,8).map(x=>x.toExponential(3)).join(' '));
const tan=t=>{const h=1e-9;return L.unit(L.sub(cpt(t+h),cpt(Math.max(0,t-h))));};
const ref=tan(0.02);   // direction well away from T
let [S0,S1]=X.S,seeds=[null,null];
const offs=q=>X.S.map((S,i)=>{const fo=L.foot(S,q,seeds[i]);seeds[i]=[fo.u,fo.v];return X.sig[i]*fo.d-X.r;});
console.log('t, |Y-T|, tangent.ref, projection of (Y-T) on ref, dist to offset0 - r, offset1 - r');
let prevProj=null,reversals=[];
const ts=[];for(let e=-9;e<=-1.5;e+=0.125)ts.push(Math.pow(10,e));ts.unshift(0);
for(const t of ts){const Y=cpt(t),pr=L.dot(L.sub(Y,Tp),ref),o=offs(Y);
  console.log(t.toExponential(3),L.dist(Y,Tp).toExponential(3),L.dot(tan(t),ref).toFixed(6),pr.toExponential(4),o[0].toExponential(3),o[1].toExponential(3));
  if(prevProj!==null&&pr<prevProj)reversals.push(t);prevProj=pr;}
// fine scan for reversal of the projection
let last=null,rev=[];for(let i=0;i<=20000;i++){const t=0.003*i/20000,pr=L.dot(L.sub(cpt(t),Tp),ref);if(last!==null&&pr<last-1e-15)rev.push(t);last=pr;}
console.log('t where the projection on the far direction decreases (0..3e-3, 20000 steps):',rev.length?rev[0].toExponential(3)+' .. '+rev[rev.length-1].toExponential(3)+' ('+rev.length+' steps)':'none');
// minimum of tangent.ref over [0, 3e-3]
let mt=1,tm=0;for(let i=0;i<=20000;i++){const t=0.003*i/20000,d=L.dot(tan(t),ref);if(d<mt){mt=d;tm=t;}}
console.log('min tangent.ref on [0,3e-3]:',mt.toFixed(6),'at t',tm.toExponential(3),'point',L.dist(cpt(tm),Tp).toExponential(3),'m from T');
