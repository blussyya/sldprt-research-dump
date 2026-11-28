// NOTE: method failed: the two fins of these edges do not share a parameterisation (different knots), so "same t" is not the same point. Superseded by c5c_trim.js (Parasolid (u,v) at the trimmed ends).
// Claim 5: what Parasolid's 2D (u, v) on a blend is. For SP_CURVE edges with one fin on a blend and one
// on an exactly evaluated surface: take points X(t) of the exact fin, and the blend fin's 2D point at
// the same parameter t (only meaningful if the two fins share a parameterisation: checked by knots and
// by the smoothness of the result). Compare u with the arc length s of the blend's spine at X, and v
// with the angle fraction phi across the section (0 at support 0's contact).
// usage: node c5a_uv.js edgeId[,..] [file]
const {load,FACE}=require('./lib');
const ids=(process.argv[2]||'11180,11197,11178,11196').split(',').map(Number);
const {M,G,Fit}=load(process.argv[3]||FACE,'conv-31a5f28');
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const spines=new Map();
function spineData(b){if(spines.has(b))return spines.get(b);const sp=Fit.spineOf(b,1e-8).curve,[a,z]=G.curveRange(sp),NN=20000,cum=[0];let prev=G.curvePoint(sp,a);
  for(let i=1;i<=NN;i++){const q=G.curvePoint(sp,a+(z-a)*i/NN);cum.push(cum[i-1]+G.dist(q,prev));prev=q;}
  const arc=t=>{const x=(t-a)/(z-a)*NN,i=Math.max(0,Math.min(NN-1,Math.floor(x)));return cum[i]+(cum[i+1]-cum[i])*(x-i);};
  const d={sp,arc,L:cum[NN]};spines.set(b,d);return d;}
const lsq=(xs,ys)=>{const n=xs.length,mx=xs.reduce((a,b)=>a+b)/n,my=ys.reduce((a,b)=>a+b)/n;let sxy=0,sxx=0;for(let i=0;i<n;i++){sxy+=(xs[i]-mx)*(ys[i]-my);sxx+=(xs[i]-mx)**2;}
  const k=sxy/sxx,a=my-k*mx;return {k,a,res:Math.max(...xs.map((x,i)=>Math.abs(ys[i]-(a+k*x))))};};
for(const id of ids){const e=M.edges.get(id);
  const fins=(e.pcurves||[]).map(pc=>{let k=pc.curve;if(k.type==='trimmed')k=k.basis;return {pc,k};}).filter(x=>x.k.type==='spcurve');
  const fb=fins.find(x=>x.k.surface.type==='blend'),fx=fins.find(x=>!blendish(x.k.surface));
  if(!fb||!fx){console.log('edge',id,'no blend+exact fin pair');continue;}
  const b=fb.k.surface,r=Math.abs(b.range[0]),{sp,arc,L}=spineData(b);
  const kn=c=>c.c2.knots.length+' knots '+c.c2.knots[0].toFixed(6)+'..'+c.c2.knots[c.c2.knots.length-1].toFixed(6)+' deg '+c.c2.degree+' n '+c.c2.ctrl.length;
  const sameKnots=JSON.stringify(fb.k.c2.knots)===JSON.stringify(fx.k.c2.knots);
  const P=e.v.map(v=>M.vertices.get(v).p),ta=G.curveProject(fx.k,P[0]).t,tb=G.curveProject(fx.k,P[1]).t;
  console.log('edge',id,'blend',b.node,'r',r,'spine L',L.toFixed(6),'| blend fin face',fb.pc.face,(fb.pc.sameSense?'+':'-'),kn(fb.k),'| exact fin face',fx.pc.face,(fx.pc.sameSense?'+':'-'),fx.k.surface.type+fx.k.surface.node,kn(fx.k),'| same knots',sameKnots,'| vertices at exact-fin t',ta.toFixed(6),tb.toFixed(6));
  const us=[],ss=[],vs=[],ph=[];let pipe=0;const N=40;
  for(let i=0;i<=N;i++){const t=ta+(tb-ta)*i/N,X=G.curvePoint(fx.k,t),q=G.curvePoint(fb.k.c2,t),pr=G.curveProject(sp,X),c=G.curvePoint(sp,pr.t);
    const P1=Fit.contact(b,0,c,new Map()),P2=Fit.contact(b,1,c,new Map()),ang=(p,w)=>Math.acos(Math.max(-1,Math.min(1,G.dot(G.unit(G.sub(p,c)),G.unit(G.sub(w,c))))));
    us.push(q[0]);vs.push(q[1]);ss.push(arc(pr.t));ph.push(ang(P1,X)/ang(P1,P2));pipe=Math.max(pipe,Math.abs(pr.d-r));
    if(i%10===0)console.log('   t',t.toFixed(6),'u',q[0].toFixed(7),'s',arc(pr.t).toFixed(7),'u-s',(q[0]-arc(pr.t)).toExponential(4),'v',q[1].toFixed(5),'phi',ph[i].toFixed(5));}
  const f=lsq(ss,us),g=lsq(ph,vs);
  console.log('   u = a + k s : k',f.k.toFixed(6),'a',f.a.toExponential(4),'max residual',f.res.toExponential(2),'m | v = a + k phi : k',g.k.toFixed(4),'a',g.a.toFixed(4),'res',g.res.toExponential(2),'| X on pipe max',pipe.toExponential(1));
}
