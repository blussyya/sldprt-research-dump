// Shape of the converter's fitted spine near the T point, against the exact spine (the offsets'
// intersection, marched here), in a frame at T: e1 along the spine far from T, e2 across.
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const FACE=+process.argv[2],f=JSON.parse(fs.readFileSync(process.argv[3]));
const X=E.setup(FACE),sp=X.spine,Tp=sp.start.p,c=f.spine.curve;
function cpt(t){const p=c.degree,U=c.knots,n=c.ctrl.length;const k=L.findSpan(n,p,U,t),{N}=L.ders1(k,t,p,U);let P=[0,0,0],W=0;
  for(let j=0;j<=p;j++){const i=k-p+j,w=c.weights?c.weights[i]:1;P=L.add(P,L.mul(c.ctrl[i],N[j]*w));W+=N[j]*w;}return L.mul(P,1/W);}
// exact branch near T: march from chart[1] (54 um from T) towards T, 5 nm steps within 30 um
let minD=Infinity;
const pts=E.march(X,sp.chart[1],L.sub(sp.chart[0],sp.chart[1]),2e-6,(st)=>{const d=L.dist(st.C,Tp);minD=Math.min(minD,d);return d>minD+1e-5;},
  {hcap:st=>L.dist(st.C,Tp)<3e-5?5e-9:2e-6,maxTurn:0.01});
let km=0;pts.forEach((s,i)=>{if(L.dist(s.C,Tp)<L.dist(pts[km].C,Tp))km=i;});
const inc=pts.slice(0,km+1),out=pts.slice(km);
const e1=L.unit(L.sub(sp.chart[1],Tp));
const w=L.sub(cpt(3.162e-4),Tp),e2=L.unit(L.sub(w,L.mul(e1,L.dot(w,e1)))),e3=L.cross(e1,e2);
const fr=q=>{const d=L.sub(q,Tp);return [L.dot(d,e1),L.dot(d,e2),L.dot(d,e3)].map(x=>(x*1e6).toFixed(4));};
console.log('frame at the T point; coordinates in um: e1 towards chart[1], e2 across (the fitted spine side), e3 normal');
console.log('exact branch: closest approach',(L.dist(inc[inc.length-1].C,Tp)*1e6).toFixed(4),'um at',fr(inc[inc.length-1].C).join(','));
for(const d of [20e-6,10e-6,5e-6,3e-6,2.5e-6]){const a=inc.find(s=>L.dist(s.C,Tp)<=d),b=out.find(s=>L.dist(s.C,Tp)>=d);
  console.log('  exact at |C-T| =',(d*1e6).toFixed(1),'um: incoming',fr(a.C).join(','),' outgoing (after the turn)',b?fr(b.C).join(','):'-');}
const nearestExact=q=>{let bd=Infinity,bi=0;inc.forEach((s,i)=>{const d=L.dist(s.C,q);if(d<bd){bd=d;bi=i;}});
  // refine on the segment(s) next to bi
  let best=bd;for(const j of [bi-1,bi]){if(j<0||j+1>=inc.length)continue;const a=inc[j].C,b=inc[j+1].C,ab=L.sub(b,a),t=Math.max(0,Math.min(1,L.dot(L.sub(q,a),ab)/L.dot(ab,ab)));best=Math.min(best,L.dist(q,L.add(a,L.mul(ab,t))));}
  return {d:best,end:bi===inc.length-1};};
console.log('fitted spine: t, coordinates (um), tangent angle in the e1-e2 plane (deg), distance to the exact incoming branch (m)');
let prevAng=null;
for(let i=0;i<=40;i++){const t=1.5e-3*i/40,Y=cpt(t),Yh=cpt(t+1e-8),tg=L.sub(Yh,Y),ang=Math.atan2(L.dot(tg,e2),L.dot(tg,e1))*180/Math.PI,ne=nearestExact(Y);
  console.log(t.toExponential(3),fr(Y).join(','),ang.toFixed(1),ne.d.toExponential(3)+(ne.end?' (nearest is the closest-approach end)':''));}
