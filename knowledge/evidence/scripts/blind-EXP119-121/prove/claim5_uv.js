// Claim 5: what Parasolid's 2D (u, v) of an SP_CURVE on a constant-radius rolling-ball blend means.
// Data: every SP_CURVE on a blend. A TRIMMED_CURVE's 3D ends (point_1, point_2) sit at its parameters
// (parm_1, parm_2); an untrimmed one's 2D range ends sit at the edge's vertices (by sense). So c2 gives
// Parasolid's (u, v) at known 3D points.
// For each such point: v against the angle fraction from support 0 (exactblend.frac); u against the
// spine's arc length between sections (exactblend.arcLength).
// Control A: the same pairing on SP_CURVEs on exact surfaces: surface(c2(parm)) must land on point_k.
// Control B: frac() on synthetic points at known fractions; arcLength() on a known circle.
// usage: node claim5_uv.js <conv dir> <out.json> [v-test seconds] [u-test seconds] [only these blend nodes, comma list, or 'all'] [skipNested|-] [seconds per blend]
const dir=require('path').resolve(process.argv[2]),out=process.argv[3],vBudget=+(process.argv[4]||300),uBudget=+(process.argv[5]||150);
const S=require(dir+'/src'),N=require(dir+'/src/brep/native'),G=require(dir+'/src/geom/eval'),fs=require('fs');
const X=require('./exactblend')(G);
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const res={controlA:{n:0,max:0,byType:{}},controlB:{},points:[],blends:{}};
// ---- collect SP_CURVEs. Trimmed: parm_k <-> point_k. Untrimmed (an edge's or a fin's whole 2D curve):
// the 2D range's start <-> the edge's start vertex when the curve runs along the edge (sameSense), else
// its end vertex. Control A checks both pairings on exact surfaces.
const seen=new Set(),items=[];res.untrimmed=0;
for(const e of M.edges.values()){
  const cs=[{curve:e.curve,face:null,same:e.sameSense}].concat((e.pcurves||[]).map(pc=>({curve:pc.curve,face:pc.face,same:pc.sameSense})));
  for(const {curve,face,same} of cs){if(!curve||seen.has(curve))continue;seen.add(curve);
    if(curve.type==='trimmed'&&curve.basis.type==='spcurve'){if(curve.p0&&curve.p1)items.push({e,face,sc:curve.basis,kind:'trimmed',ends:[[curve.t0,curve.p0],[curve.t1,curve.p1]]});}
    else if(curve.type==='spcurve'&&e.v){res.untrimmed++;const [a,b]=G.curveRange(curve.c2),P0=M.vertices.get(e.v[0]).p,P1=M.vertices.get(e.v[1]).p;
      items.push({e,face,sc:curve,kind:'untrimmed',ends:same?[[a,P0],[b,P1]]:[[a,P1],[b,P0]]});}}
}
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
// ---- control A
res.controlA={};
for(const it of items){const s=it.sc.surface;if(blendish(s))continue;
  const k=res.controlA[it.kind]||(res.controlA[it.kind]={n:0,max:0,over1e8:0,overTol:0,swappedBetter:0,byType:{}});
  const ev=t=>{const q=G.bsplineCurve(it.sc.c2,t).p;return G.surfaceEval(s,q[0],q[1]).p;};
  const d=Math.max(dist(ev(it.ends[0][0]),it.ends[0][1]),dist(ev(it.ends[1][0]),it.ends[1][1]));
  const dsw=Math.max(dist(ev(it.ends[0][0]),it.ends[1][1]),dist(ev(it.ends[1][0]),it.ends[0][1]));
  k.n++;k.max=Math.max(k.max,d);if(d>1e-8)k.over1e8++;if(d>Math.max(1e-8,it.e.tolerance||0,it.sc.tolerance||0))k.overTol++;if(dsw<d)k.swappedBetter++;
  const b=k.byType[s.type]||(k.byType[s.type]={n:0,max:0});b.n++;b.max=Math.max(b.max,d);}
function dist(a,b){return G.dist(a,b);}
// ---- control B: synthetic points at known fractions on a real blend; a circle's arc length
{
  const b=M.faces.find(f=>f.surface.type==='blend'&&f.surface.spine.type==='intersection'&&!f.surface.surfaces.some(blendish)).surface;
  // a point on its spine: the chart's middle point corrected onto the spine
  const sp=b.spine.type==='trimmed'?b.spine.basis:b.spine,m=sp.chart[Math.floor(sp.chart.length/2)];
  const c=X.spinePoint(b,m),sec=X.section(b,c.p),a1=G.sub(sec.P1,c.p),a2=G.sub(sec.P2,c.p),ax=G.unit(G.cross(a1,a2));
  const tot=Math.atan2(G.dot(G.cross(a1,a2),ax),G.dot(a1,a2));let maxF=0,maxPipe=0;
  for(const f of [0,0.1,0.25,0.5,0.73,0.9,1]){const P=G.add(c.p,G.rotate(a1,ax,f*tot)),r=X.frac(b,P);maxF=Math.max(maxF,Math.abs(r.f-f));maxPipe=Math.max(maxPipe,Math.abs(r.pipe));}
  // a known miss: 1e-6 m outwards must read as pipe = 1e-6
  const Pm=G.add(c.p,G.mul(G.unit(a1),X.radius(b)+1e-6)),rm=X.frac(b,Pm);
  res.controlB.blend=b.node;res.controlB.fracMaxErr=maxF;res.controlB.pipeMax=maxPipe;res.controlB.knownOffset1e6=rm.pipe;
  res.controlB.contactR=[G.norm(a1)-X.radius(b),G.norm(a2)-X.radius(b)];
  // arc length on a synthetic intersection: cylinder r = 0.01 cut by the plane z = 0 -> a circle.
  // Points at 0.3 rad and 2.1 rad: length 0.018 m exactly. Through a fake blend object.
  const cyl={type:'cylinder',p:[0,0,0],a:[0,0,1],x:[1,0,0],r:0.01},pl={type:'plane',p:[0,0,0],n:[0,0,1],x:[1,0,0]};
  const fake={type:'blend',range:[0.001,0.001],surfaces:[pl,cyl],spine:{type:'intersection',surfaces:[cyl,pl],chart:Array.from({length:33},(_,k)=>[0.01*Math.cos(k*Math.PI/16),0.01*Math.sin(k*Math.PI/16),0])},node:'fake'};
  const P0=[0.0095*Math.cos(0.3),0.0095*Math.sin(0.3),0],P1=[0.0095*Math.cos(2.1),0.0095*Math.sin(2.1),0];
  const L=X.arcLength(fake,P0,P1,1e-4);res.controlB.circleArc={got:Math.abs(L.s),want:0.018,err:Math.abs(Math.abs(L.s)-0.018),estErr:L.err};
}
console.log('controls',JSON.stringify(res.controlA),JSON.stringify(res.controlB));
console.log('points per kind on blends: see SUMMARY');
// ---- blend points
const byBlend=new Map();
for(const it of items){const s=it.sc.surface;if(s.type!=='blend')continue;
  try{X.radius(s);}catch(err){continue;}
  if(!byBlend.has(s))byBlend.set(s,[]);const L=byBlend.get(s);
  const vs=it.sc.c2.ctrl.map(z=>z[1]),vConst=Math.max(...vs)-Math.min(...vs)<1e-9;
  it.ends.forEach(([t,p],end)=>{const q=G.bsplineCurve(it.sc.c2,t).p;
    if(L.some(z=>G.dist(z.p,p)<1e-10&&Math.abs(z.u-q[0])<1e-9&&Math.abs(z.v-q[1])<1e-9))return;   // the same point from another curve
    L.push({edge:it.e.id,face:it.face,kind:it.kind,end,u:q[0],v:q[1],p,vConst});});
}
const skipNested=process.argv[7]==='skipNested',perBlend=+(process.argv[8]||1e9);   // seconds per blend and phase
// Phase V: v against the angle fraction, all blends (blends whose supports or spine surfaces are blends
// last, since my evaluator nests there), within vBudget seconds. Phase U: u against spine arc length on
// the blends that have points on distinct sections, within uBudget seconds.
const spOf=b=>b.spine.type==='trimmed'?b.spine.basis:b.spine;
const nestedOf=b=>b.surfaces.some(blendish)||(spOf(b).surfaces||[]).some(blendish);
const only=process.argv[6]&&process.argv[6]!=='all'?process.argv[6].split(',').map(Number):null;
const order=[...byBlend.keys()].filter(b=>(!only||only.includes(b.node))&&!(skipNested&&nestedOf(b)&&!(only&&only.includes(b.node)))).sort((a,b)=>nestedOf(a)-nestedOf(b));
const skippedV=[],tV=Date.now();
for(const b of order){const pts=byBlend.get(b);
  const B={node:b.node,r:X.radius(b),n:pts.length,spine:spOf(b).type,nested:nestedOf(b)};
  if((Date.now()-tV)/1000>vBudget){skippedV.push(b.node);continue;}
  const t=Date.now();X.setDeadline(t+perBlend*1000);
  try{
    for(const q of pts){const f=X.frac(b,q.p);q.f=f.f;q.pipe=f.pipe;q.inPlane=f.inPlane;q.tot=f.tot;q.c=f.c;q.contactR=Math.max(Math.abs(f.contactR[0]),Math.abs(f.contactR[1]));}
    // which support does v count from: v = f (support 0) or v = 1 - f (support 1)
    const e0=Math.max(...pts.map(q=>Math.abs(q.v-q.f))),e1=Math.max(...pts.map(q=>Math.abs(q.v-(1-q.f))));
    B.vFromSupport0Max=e0;B.vFromSupport1Max=e1;B.counts=e0<=e1?0:1;B.vErr=Math.min(e0,e1);
    B.vErrMetres=Math.max(...pts.map(q=>Math.abs(q.v-(B.counts?1-q.f:q.f))*q.tot*B.r));
    const mids=pts.filter(q=>q.v>0.02&&q.v<0.98);B.mid=mids.length;
    B.midErr=Math.max(0,...mids.map(q=>Math.abs(q.v-(B.counts?1-q.f:q.f))));
    B.pipeMax=Math.max(...pts.map(q=>Math.abs(q.pipe)));B.inPlaneMax=Math.max(...pts.map(q=>Math.abs(q.inPlane)));B.contactRMax=Math.max(...pts.map(q=>q.contactR));
  }catch(err){B.error=err.message;}
  B.msV=Date.now()-t;res.blends[b.node]=B;fs.writeFileSync(out,JSON.stringify(res));   // partial, in case of a timeout
  console.log('V blend',b.node,'nested',B.nested,'n',B.n,'ms',B.msV,B.error?'ERROR '+B.error:('counts from support '+B.counts+' vErr '+B.vErr.toExponential(2)+' ('+B.vErrMetres.toExponential(2)+' m) mid '+B.mid+' midErr '+B.midErr.toExponential(2)+' pipe '+B.pipeMax.toExponential(1)));
}
// Phase U
const tU=Date.now(),skippedU=[];
const chartPos=(chart,q)=>{let best=Infinity,pos=0,acc=0;for(let i=0;i+1<chart.length;i++){const a=chart[i],d=G.sub(chart[i+1],a),L=G.norm(d),t=Math.max(0,Math.min(1,G.dot(G.sub(q,a),d)/(L*L||1))),dd=G.dist(G.add(a,G.mul(d,t)),q);if(dd<best){best=dd;pos=acc+t*L;}acc+=L;}return pos;};
for(const b of order){const B=res.blends[b.node],pts=byBlend.get(b);if(!B||B.error||pts[0].c===undefined)continue;
  const us=pts.map(q=>q.u);if(Math.max(...us)-Math.min(...us)<1e-3)continue;
  if((Date.now()-tU)/1000>uBudget){skippedU.push(b.node);continue;}
  const t=Date.now();X.setDeadline(t+perBlend*1000);
  try{
    const sp=spOf(b);
    if(sp.type==='intersection'){
      // one march along the spine through all the points' sections, in chart order
      const ord=pts.map(q=>({q,pos:chartPos(sp.chart,q.c)})).sort((a,z)=>a.pos-z.pos);
      const [S1,S2]=sp.surfaces;let acc=0,accErr=0;ord[0].q.s=0;
      for(let k=1;k<ord.length;k++){const A=ord[k-1].q.c,Z=ord[k].q.c;if(G.dist(A,Z)<1e-12){ord[k].q.s=acc;continue;}
        const a=X.spinePoint(b,A);let T=a.T;if(G.dot(G.sub(Z,A),T)<0)T=G.mul(T,-1);
        const L1=X.marchLen(S1,S2,A,Z,T,2e-4),L2=X.marchLen(S1,S2,A,Z,T,1e-4);acc+=(4*L2-L1)/3;accErr+=Math.abs(L2-L1)/3;ord[k].q.s=acc;}
      B.sErr=accErr;
    }else{const ref=pts[0];for(const q of pts){const L=X.arcLength(b,ref.p,q.p,1e-4);q.s=L.s;}B.sErr=0;}
    // least squares u = a s + c
    const n=pts.length,ms=pts.reduce((z,q)=>z+q.s,0)/n,mu=pts.reduce((z,q)=>z+q.u,0)/n;let sxx=0,sxy=0;for(const q of pts){sxx+=(q.s-ms)**2;sxy+=(q.s-ms)*(q.u-mu);}
    const a=sxy/sxx;B.uSlope=a;B.uSlopeMinus1=Math.abs(a)-1;B.uResidualMax=Math.max(...pts.map(q=>Math.abs(q.u-mu-a*(q.s-ms))));B.sSpan=Math.max(...pts.map(q=>q.s))-Math.min(...pts.map(q=>q.s));
    B.uOffsetFromArc=[Math.min(...pts.map(q=>q.u-Math.sign(a)*q.s)),Math.max(...pts.map(q=>q.u-Math.sign(a)*q.s))];
  }catch(err){B.uError=err.message;}
  B.msU=Date.now()-t;fs.writeFileSync(out,JSON.stringify(res));
  if(B.uSlope!==undefined)console.log('U blend',b.node,'r',B.r,'n',B.n,'spine',B.spine,'nested',B.nested,'ms',B.msU,'slope',B.uSlope.toFixed(7),'|slope|-1',B.uSlopeMinus1.toExponential(3),'resid',B.uResidualMax.toExponential(2),'s span',B.sSpan.toExponential(3),'s err',B.sErr.toExponential(1));
  else console.log('U blend',b.node,'ERROR',B.uError);
}
for(const [b,pts] of byBlend)res.points.push(...pts.map(q=>({blend:b.node,edge:q.edge,face:q.face,kind:q.kind,end:q.end,u:q.u,v:q.v,f:q.f,pipe:q.pipe,s:q.s,vConst:q.vConst})));
res.skippedV=skippedV;res.skippedU=skippedU;res.footFails=X.stats().footFails;
fs.writeFileSync(out,JSON.stringify(res));
const Bs=Object.values(res.blends),ok=Bs.filter(b=>!b.error);
console.log('SUMMARY SP_CURVEs',items.length,'of them untrimmed',res.untrimmed,'skipNested',skipNested,'blends in run',order.length,'blends with points',byBlend.size,'done',Bs.length,'errors',Bs.length-ok.length,'skipped (time)',skippedV.length);
console.log('v: max |v - frac| over blends (best support):',Math.max(...ok.map(b=>b.vErr)),'in metres',Math.max(...ok.map(b=>b.vErrMetres)));
console.log('v: blends counting from support 0:',ok.filter(b=>b.counts===0).length,'from support 1:',ok.filter(b=>b.counts===1).length,'support-1 blends:',ok.filter(b=>b.counts===1).map(b=>b.node).join(','));
console.log('v: points with 0.02<v<0.98:',ok.reduce((s,b)=>s+b.mid,0),'max err there',Math.max(...ok.map(b=>b.midErr)));
console.log('blends where neither support fits within 1e-6:',JSON.stringify(ok.filter(b=>b.vErr>1e-6).map(b=>[b.node,b.vFromSupport0Max,b.vFromSupport1Max,b.n])));
console.log('pipe residual max',Math.max(...ok.map(b=>b.pipeMax)),'in-plane max',Math.max(...ok.map(b=>b.inPlaneMax)),'contact radius max',Math.max(...ok.map(b=>b.contactRMax)));
const ub=ok.filter(b=>b.uSlope!==undefined);
console.log('u: blends tested',ub.length,'skipped (time)',skippedU.length,'|slope|-1 range',Math.min(...ub.map(b=>b.uSlopeMinus1)),Math.max(...ub.map(b=>b.uSlopeMinus1)),'max residual',Math.max(...ub.map(b=>b.uResidualMax)));
console.log('errors:',JSON.stringify(Bs.filter(b=>b.error||b.uError).map(b=>[b.node,b.error||b.uError])));
console.log('foot fails',res.footFails);
