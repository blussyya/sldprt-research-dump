// Near the T end: the rows against the feet of the converter's own fitted spine (its reference in
// the fit check, rebuilt here with the own foot finder), measured across that foot curve.
// Shows what a check against the fitted spine sees, next to the exact contact curves.
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const FACE=+process.argv[2],f=JSON.parse(fs.readFileSync(process.argv[3])),UMAX=+(process.argv[4]||2e-3);
const X=E.setup(FACE),c=f.spine.curve,[ta,tb]=f.uRange;
const s={du:f.surface.du,dv:f.surface.dv,ku:f.surface.ku,kv:f.surface.kv,ctrl:f.surface.ctrl,weights:f.surface.weights};
function cpt(t){const p=c.degree,U=c.knots,n=c.ctrl.length;const k=L.findSpan(n,p,U,t),{N}=L.ders1(k,t,p,U);let P=[0,0,0],W=0;
  for(let j=0;j<=p;j++){const i=k-p+j,w=c.weights?c.weights[i]:1;P=L.add(P,L.mul(c.ctrl[i],N[j]*w));W+=N[j]*w;}return L.mul(P,1/W);}
const seeds=[null,null];
const footOf=(i,q)=>{const r=L.foot(X.S[i],q,seeds[i]);seeds[i]=[r.u,r.v];return r.p;};
// the fitted spine parameter nearest a point, by a fine scan then golden
const tNear=q=>{let bt=0,bd=Infinity;for(let k=0;k<=4000;k++){const t=ta+(Math.min(tb,ta+UMAX*1.5*(tb-ta))-ta)*k/4000,d=L.dist(cpt(t),q);if(d<bd){bd=d;bt=t;}}
  let a=Math.max(ta,bt-1e-6),b=bt+1e-6;for(let k=0;k<80;k++){const m1=a+(b-a)*0.382,m2=a+(b-a)*0.618;if(L.dist(cpt(m1),q)<L.dist(cpt(m2),q))b=m2;else a=m1;}return (a+b)/2;};
let mx=[0,0];
console.log('u, t, |C-T| of the fitted spine point, row v=0 / v=1 across the fitted-spine foot curve (m)');
for(let i=0;i<=60;i++){const u=UMAX*i/60,out=[];
  for(const vb of [0,1]){const q=L.surf(s,u,vb).p;
    // station: the fitted spine point whose foot on support vb is nearest q (golden on t)
    let a=ta,b=Math.min(tb,ta+UMAX*1.5*(tb-ta));let best=null;
    {let bt=a,bd=Infinity;for(let k=0;k<=400;k++){const t=a+(b-a)*k/400,d=L.dist(footOf(vb,cpt(t)),q);if(d<bd){bd=d;bt=t;}}
      let lo=Math.max(ta,bt-(b-a)/400),hi=Math.min(b,bt+(b-a)/400);for(let k=0;k<60;k++){const m1=lo+(hi-lo)*0.382,m2=lo+(hi-lo)*0.618;if(L.dist(footOf(vb,cpt(m1)),q)<L.dist(footOf(vb,cpt(m2)),q))hi=m2;else lo=m1;}
      const t=(lo+hi)/2,P=footOf(vb,cpt(t)),h=(tb-ta)*1e-5,Pa=footOf(vb,cpt(Math.max(ta,t-h))),Pb=footOf(vb,cpt(t+h)),T=L.unit(L.sub(Pb,Pa)),w=L.sub(q,P);
      best={t,d:L.dist(q,P),across:L.norm(L.sub(w,L.mul(T,L.dot(w,T))))};}
    mx[vb]=Math.max(mx[vb],best.across);out.push(best.across.toExponential(2)+' (nearest '+best.d.toExponential(2)+')');}
  const t=ta+u*(tb-ta);console.log(u.toExponential(3),t.toExponential(3),L.dist(cpt(t),X.spine.start.p).toExponential(3),out.join('  '));}
console.log('max across the fitted-spine foot curves for u <=',UMAX,':',mx.map(x=>x.toExponential(3)).join(' / '));
