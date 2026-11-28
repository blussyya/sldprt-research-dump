// Claim 4: the SP_CURVE edges on blends said to cross the blend diagonally. For each: its fins, where
// its two vertices sit on the blend (spine arc length s, angle fraction phi across the section), and
// for edges with a fin on an exactly evaluated surface, the fin fit (converter 31a5f28) checked at 201
// points against (a) the fin's surface, (b) the exact pipe of the blend, (c) the vertices.
// usage: node c4a_diag.js edgeId[,edgeId...] [edges to also check against the blend's pipe (needs its spine fit)]
const {load,FACE}=require('./lib');
const {M,G,Fit}=load(FACE,'conv-31a5f28');
const ids=(process.argv[2]||'1192,1206,1232,11862,1171,11067,11272').split(',').map(Number);
const withSpine=(process.argv[3]||'').split(',').filter(Boolean).map(Number);
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
for(const id of ids){const e=M.edges.get(id);
  const bf=(e.pcurves||[]).find(pc=>{let k=pc.curve;if(k.type==='trimmed')k=k.basis;return k.type==='spcurve'&&k.surface.type==='blend';});
  let kb=bf.curve;if(kb.type==='trimmed')kb=kb.basis;const b=kb.surface,r=Math.abs(b.range[0]);
  const useSp=withSpine.includes(id);const t=Date.now();const sp=useSp?Fit.spineOf(b,1e-8).curve:null;const spMs=Date.now()-t;
  if(!useSp){const W=null;}
  let arc=()=>NaN,where=()=>({s:NaN,phi:NaN,pipe:NaN,th:NaN});
  if(useSp){const [a,z]=G.curveRange(sp);const NN=4000;const cum=[0];let prev=G.curvePoint(sp,a);for(let i=1;i<=NN;i++){const q=G.curvePoint(sp,a+(z-a)*i/NN);cum.push(cum[i-1]+G.dist(q,prev));prev=q;}
  arc=t=>{const x=(t-a)/(z-a)*NN,i=Math.min(NN-1,Math.floor(x));return cum[i]+(cum[i+1]-cum[i])*(x-i);};
  where=X=>{const pr=G.curveProject(sp,X),c=G.curvePoint(sp,pr.t),P1=Fit.contact(b,0,c,new Map()),P2=Fit.contact(b,1,c,new Map());
    const ang=(p,q)=>Math.acos(Math.max(-1,Math.min(1,G.dot(G.unit(G.sub(p,c)),G.unit(G.sub(q,c))))));
    return {s:arc(pr.t),phi:ang(P1,X)/ang(P1,P2),pipe:Math.abs(pr.d-r),th:ang(P1,P2)};};}
  const P=e.v.map(v=>M.vertices.get(v).p),W=P.map(where);
  const [ca,cz]=G.curveRange(kb.c2),A=G.curvePoint(kb.c2,ca),Z=G.curvePoint(kb.c2,cz);
  console.log('edge',id,'tol',e.tolerance,'blend',b.node,b.blendType,'r',r,'(spine fit ms',spMs+')','2D',A.map(x=>x.toFixed(5)).slice(0,2).join(','),'->',Z.map(x=>x.toFixed(5)).slice(0,2).join(','));
  console.log('   fins:',(e.pcurves||[]).map(pc=>{let k=pc.curve;if(k.type==='trimmed')k=k.basis;return 'face '+pc.face+' '+k.type+(k.surface?' on '+k.surface.type+k.surface.node+(blendish(k.surface)?' (blend-ish)':' (exact)'):'');}).join('; '));
  console.log('   vertices: s',W.map(w=>w.s.toFixed(6)).join(' / '),'delta s',(W[1].s-W[0].s).toExponential(2),'m; phi',W.map(w=>w.phi.toFixed(4)).join(' / '),'; pipe',W.map(w=>w.pipe.toExponential(1)).join(' / '),'; section angle',W[0].th.toFixed(3),'rad');
  const fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
  for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type!=='spcurve'||blendish(k.surface))continue;
    let res;try{res=Fit.edgeCurve(e,k,P[0],P[1],fo);}catch(x){console.log('   fin',pc.face,'threw',x.message);continue;}
    let dF=0,dPipe=0,phiMin=Infinity,phiMax=-Infinity;const N=200;
    for(let i=0;i<=N;i++){const X=G.curvePoint(res.curve,res.t0+(res.t1-res.t0)*i/N);dF=Math.max(dF,Math.abs(G.surfaceDistance(k.surface,X).d));const w=where(X);dPipe=Math.max(dPipe,w.pipe);phiMin=Math.min(phiMin,w.phi);phiMax=Math.max(phiMax,w.phi);}
    const E0=G.curvePoint(res.curve,res.t0),E1=G.curvePoint(res.curve,res.t1);
    console.log('   fit from fin face',pc.face,'('+k.surface.type+k.surface.node+'): fit error',res.error.toExponential(2),'| 201 pts: to fin surface max',dF.toExponential(2),', to blend pipe max',dPipe.toExponential(2),', phi range',phiMin.toFixed(3)+'..'+phiMax.toFixed(3),'| ends to vertices',G.dist(E0,P[0]).toExponential(1),G.dist(E1,P[1]).toExponential(1));}
}
