// Measure a converter-fitted blend surface (fit-<commit>-<face>.json from fitdump.js) against the
// exact contact curves and the exact spine solved in exact.js. Usage:
//   node measure.js <face> <fit.json> [<fit.json> ...]
// For each boundary row v = 0, 1: the distance from each row point to the exact contact curve of
// that support (nearest point on the curve), and from each exact contact point to the row (the
// other way). For the whole surface: |distance to the exact spine - r| (radial). Controls first.
'use strict';
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const {add,sub,mul,dot,cross,norm,unit,dist}=L;
const FACE=+process.argv[2],FITS=process.argv.slice(3);
const X=E.setup(FACE),sp=X.spine,r=X.r;
const Tlim=[sp.start,sp.end].find(q=>q&&q.type==='T'),Tp=Tlim&&Tlim.p;
const fits=FITS.map(f=>({file:f,...JSON.parse(fs.readFileSync(f))}));
const e3=x=>x.toExponential(3);
const S=f=>({du:f.surface.du,dv:f.surface.dv,ku:f.surface.ku,kv:f.surface.kv,ctrl:f.surface.ctrl,weights:f.surface.weights});
const fsurf=S(fits[0]),Fp=(s,u,v)=>L.surf(s,u,v).p;

/* ---- exact table: march the spine over the fitted range (plus margin) ---- */
const t0=Date.now();
const ends=[0,1].map(u=>mul(add(Fp(fsurf,u,0),Fp(fsurf,u,1)),0.5));   // row midpoints at u = 0, 1
const midG=Fp(fsurf,0.5,0.5);
const chartNear=q=>{let k=0;sp.chart.forEach((c,i)=>{if(dist(c,q)<dist(sp.chart[k],q))k=i;});return k;};
const k0=chartNear(midG),startPt=sp.chart[k0],chordDir=k0<sp.chart.length-1?sub(sp.chart[k0+1],sp.chart[k0]):sub(sp.chart[k0],sp.chart[k0-1]);
// each direction: stop once past the fitted end by 50 um (or, towards a T limit, 20 um past the
// closest approach to the T point)
function run(dir,endPt){
  let minD=Infinity;
  const hmax=FACE===13093?1e-5:2e-6;
  return E.march(X,startPt,dir,hmax,(st,out)=>{
    if(Tp&&endPt===tEndPt){const d=dist(st.C,Tp);minD=Math.min(minD,d);return d>minD+2e-5;}
    const t=out.length>1?unit(sub(st.C,out[out.length-2].C)):unit(dir);return dot(sub(st.C,endPt),t)>5e-5;},
    {hcap:st=>Tp&&dist(st.C,Tp)<3e-5?5e-9:(Tp&&dist(st.C,Tp)<1e-3?Math.max(5e-9,0.05*dist(st.C,Tp)):hmax),maxTurn:0.01});
}
// which fitted end is towards +chordDir
const fwdEnd=dot(sub(ends[1],ends[0]),chordDir)>0?ends[1]:ends[0],backEnd=fwdEnd===ends[1]?ends[0]:ends[1];
// the fitted end nearer the T point is the T end
const tEndPt=Tp?(dist(ends[0],Tp)<dist(ends[1],Tp)?ends[0]:ends[1]):null;
const A=run(chordDir,fwdEnd),B=run(mul(chordDir,-1),backEnd);
let tab=[...B.slice(1).reverse(),...A];
// towards a T limit the branch passes the T point at its closest approach and turns away: the
// blend's spine is the branch up to that point
let tEnd=null;
if(Tp){let km=0;tab.forEach((s,i)=>{if(dist(s.C,Tp)<dist(tab[km].C,Tp))km=i;});
  const towardsStart=km<tab.length/2;tab=towardsStart?tab.slice(km):tab.slice(0,km+1);if(!towardsStart)tab.reverse();
  tEnd={closest:dist(tab[0].C,Tp)};}
console.log(`FACE ${FACE}: exact table ${tab.length} stations, ${((Date.now()-t0)/1000).toFixed(1)} s; stops: ${A.stopped||'-'} / ${B.stopped||'-'}; max residual ${e3(Math.max(...tab.map(s=>s.res)))} m`);
if(Tp)console.log(`  table starts at the exact spine's closest approach to the T point: ${e3(tEnd.closest)} m`);
if(X.S.some(s=>s._corner))console.log('  corner-extension evaluations:',X.S.map(s=>s.node+':'+(s._corner||0)).join(' '));
X.S.forEach(s=>s._corner=0);

/* ---- exact point at a fractional table index (station in the plane through the interpolated
 * centre, normal to the chord) ---- */
function at(lam){
  const n=tab.length-1;lam=Math.max(0,Math.min(n,lam));let j=Math.floor(lam);if(j>=n)j=n-1;const f=lam-j;
  const a=tab[j],b=tab[j+1];if(f===0)return a;if(f===1)return b;
  const g=add(a.C,mul(sub(b.C,a.C),f)),T=unit(sub(b.C,a.C)),x0=a.x.map((q,i)=>q+(b.x[i]-q)*f);
  let st=X.station(x0,g,T);if(st.res>1e-13)st=X.station(st.x,g,T);   // one restart from where it stopped
  maxRes=Math.max(maxRes,st.res);if(st.res>1e-11)throw Error('station off '+st.res);return st;}
let maxRes=0;
const golden=(f,a,b,it)=>{const g=(Math.sqrt(5)-1)/2;let c=b-g*(b-a),d=a+g*(b-a),fc=f(c),fd=f(d);
  for(let k=0;k<(it||60);k++){if(fc<fd){b=d;d=c;fd=fc;c=b-g*(b-a);fc=f(c);}else{a=c;c=d;fc=fd;d=a+g*(b-a);fd=f(d);}}
  const x=(a+b)/2;return {x,f:f(x)};};
/* nearest point of exact curve `which` (0, 1: contacts; 'C': spine) to q */
const pick=(st,which)=>which==='C'?st.C:st.P[which];
function nearestOnCurve(q,which){
  let k=0,bd=Infinity;for(let i=0;i<tab.length;i++){const d=dist(pick(tab[i],which),q);if(d<bd){bd=d;k=i;}}
  const res=golden(l=>dist(pick(at(l),which),q),Math.max(0,k-1),Math.min(tab.length-1,k+1),64);
  const st=at(res.x);
  return {d:res.f,lam:res.x,st,atEnd:res.x<1e-6||res.x>tab.length-1-1e-6};}

/* ---- controls ---- */
console.log('CONTROLS');
// (1) Parasolid's spine chart points: distance to the exact spine (inside the table's span)
{const ds=sp.chart.map(q=>nearestOnCurve(q,'C')).filter(o=>!o.atEnd).map(o=>o.d);
  console.log(`  spine chart points inside the table: ${ds.length}/${sp.chart.length}, max distance to exact spine ${e3(Math.max(...ds))} m`);}
// (2) Parasolid's contact-edge charts (FACE 2664/13194: intersection of a blend bound and a support)
if(X.kind==='two'){const N=E.load();
  for(const l of X.face.loops)for(const co of l.coedges){const ed=N.edges.get(co.edge),c=ed.curve.type==='trimmed'?ed.curve.basis:ed.curve;
    if(c.type!=='intersection')continue;const Ssup=c.surfaces.find(s=>s.type==='bspline'),i=X.S.indexOf(Ssup);
    const os=c.chart.map(q=>nearestOnCurve(q,i)),inside=os.filter(o=>!o.atEnd);
    console.log(`  edge ${ed.id} chart (contact with support ${i}, node ${Ssup.node}): ${inside.length}/${os.length} inside the table, max distance to exact contact ${e3(Math.max(0,...inside.map(o=>o.d)))} m; at the table end: ${os.filter(o=>o.atEnd).map(o=>e3(o.d)).join(' ')||'none'}`);}}
else{ // crease chart: on the crease solved alone, and the spine table's crease contacts against it
  const K=X.crease;let mx=0;for(const q of K.chart){const fA=L.foot(X.A,q),fD=L.foot(X.D,q);
    const T=unit(sub(K.chart[Math.min(K.chart.length-1,K.chart.indexOf(q)+1)],K.chart[Math.max(0,K.chart.indexOf(q)-1)]));
    const c=X.creaseAt([fA.u,fA.v,fD.u,fD.v],q,T);mx=Math.max(mx,dist(c.K,q));}
  console.log(`  crease chart points (${K.chart.length}) to the own crease solver: max ${e3(mx)} m`);
  let mk=0;for(let i=0;i<tab.length;i+=Math.max(1,Math.floor(tab.length/50))){const st=tab[i];
    const c=X.creaseAt(st.x.slice(2),st.K,st.tK);mk=Math.max(mk,dist(c.K,st.K));}
  console.log(`  spine table's crease contacts re-solved on the crease alone (plane normal to the crease): max ${e3(mk)} m`);
  let mr=0;for(let i=0;i<tab.length;i+=Math.max(1,Math.floor(tab.length/50))){const st=tab[i];mr=Math.max(mr,Math.abs(dist(st.C,st.P[0])-r),Math.abs(dist(st.C,st.P[1])-r));}
  console.log(`  table: |centre-contact| - r over 50 stations: max ${e3(mr)} m`);}
// (3) synthetic points at known distances from the contact curves and the pipe
{let worst=0,worstAlong=0,worstR=0;const deltas=[1e-9,1e-8,1e-7,5.8e-7];
  for(const lam of [0.37,tab.length*0.25+0.5,tab.length*0.5+0.3,tab.length*0.75+0.7,tab.length-1.6].map(x=>Math.min(tab.length-1.5,Math.max(0.37,x)))){
    const st=at(lam),stA=at(lam-0.01),stB=at(lam+0.01);
    for(const i of [0,1]){const t=unit(sub(stB.P[i],stA.P[i])),n=unit(sub(st.C,st.P[i])),m=unit(cross(t,n));
      for(const d of deltas)for(const dir of [n,m]){const q=add(st.P[i],mul(dir,d)),o=nearestOnCurve(q,i);worst=Math.max(worst,Math.abs(o.d-d)/d);}
      const o=nearestOnCurve(add(st.P[i],mul(t,1e-8)),i);worstAlong=Math.max(worstAlong,o.d);}
    // radial: along the section's mid-arc direction (in the normal plane of the spine). Not where
    // the spine turns within r (the T region): there a point r away has no local nearest point.
    if(!Tp||dist(st.C,Tp)>1e-4){const m=unit(add(sub(st.P[0],st.C),sub(st.P[1],st.C)));
      for(const d of [1e-9,1e-8,1e-7]){const q=add(st.C,mul(m,r+d)),o=nearestOnCurve(q,'C');worstR=Math.max(worstR,Math.abs(Math.abs(o.d-r)-d)/d);}}}
  console.log(`  synthetic points 1e-9..5.8e-7 m off a contact curve (across in the surface and along the normal): worst relative error ${e3(worst)}`);
  console.log(`  synthetic point 1e-8 m along a contact curve: worst measured ${e3(worstAlong)} m (want ~0)`);
  console.log(`  synthetic points r+1e-9..1e-7 m from the spine (stations over 0.1 mm from any T point): worst relative radial error ${e3(worstR)}`);}
// (4) own evaluator against the converter's on the fitted surface
{const G=require('/home/user/solidworks-converters/src/geom/eval');let m=0;
  for(const f of fits){const s=S(f);for(let k=0;k<500;k++){const u=Math.random(),v=Math.random();m=Math.max(m,dist(Fp(s,u,v),G.bsplineSurface({...s,uClosed:false,vClosed:false},u,v).p));}}
  console.log(`  own evaluator vs converter's on the fitted surfaces: max ${e3(m)} m`);}

/* ---- measurements ---- */
const dT=st=>Tp?dist(st.C,Tp):Infinity;
for(const f of fits){
  const s=S(f),nu=s.ctrl.length;
  const kn=[...new Set(s.ku)].filter(k=>k>=0&&k<=1);
  let us=[];for(let i=0;i+1<kn.length;i++)for(let j=0;j<10;j++)us.push(kn[i]+(kn[i+1]-kn[i])*j/10);
  for(let j=0;j<=2000;j++)us.push(j/2000);
  for(let e=-9;e<=-2;e+=0.25)us.push(Math.pow(10,e));
  us.push(1);us=[...new Set(us)].sort((a,b)=>a-b);
  console.log(`\nFIT ${f.head} face ${f.face}: reported error ${e3(f.error)} m; ${nu} x ${s.ctrl[0].length} control points, ${kn.length-1} u spans; ${us.length} u samples`);
  const bands=[[0,2.3e-6],[2.3e-6,5e-6],[5e-6,2e-5],[2e-5,1e-4],[1e-4,Infinity]];
  const rows=[];
  for(const vb of [0,1]){
    const recs=us.map(u=>{const q=Fp(s,u,vb),o=nearestOnCurve(q,vb),o2=nearestOnCurve(q,1-vb);return {u,d:o.d,other:o2.d,dT:dT(o.st),atEnd:o.atEnd};});
    const bad=recs.filter(x=>x.d>1e-8);
    const mx=recs.reduce((a,b)=>b.d>a.d?b:a);
    console.log(` row v=${vb} -> exact contact ${vb}: max ${e3(mx.d)} m at u=${mx.u.toExponential(3)} (exact station ${e3(mx.dT)} m from T${mx.atEnd?', at the table end':''}); over 1e-8: ${bad.length}/${recs.length}; vs the other contact: min ${e3(Math.min(...recs.map(x=>x.other)))} m`);
    if(Tp)for(const [a,b] of bands){const g=recs.filter(x=>x.dT>=a&&x.dT<b);if(!g.length)continue;const m2=g.reduce((p,q)=>q.d>p.d?q:p);
      console.log(`    stations ${e3(a)}..${e3(b)} m from T: ${g.length} samples, max ${e3(m2.d)} m at u=${m2.u.toExponential(3)}, over 1e-8: ${g.filter(x=>x.d>1e-8).length}`);}
    if(bad.length&&bad.length<=40)console.log('    over the bar: '+bad.map(x=>`u=${x.u.toExponential(3)} d=${e3(x.d)} dT=${e3(x.dT)}`).join('; '));
    else if(bad.length)console.log('    over the bar, u range: '+e3(Math.min(...bad.map(x=>x.u)))+'..'+e3(Math.max(...bad.map(x=>x.u))));
    // the other way: exact contact points to the row (only stations the fitted u range covers)
    const R=[];for(let j=0;j<=20000;j++)R.push(Fp(s,j/20000,vb));
    let mo=null,overO=0,nO=0;
    const rowFirst=Fp(s,0,vb),rowLast=Fp(s,1,vb);
    for(let i=0;i<tab.length;i++){const P=tab[i].P[vb];let k=0,bd=Infinity;for(let j=0;j<R.length;j++){const d=dist(R[j],P);if(d<bd){bd=d;k=j;}}
      if(k===0||k===R.length-1)continue;   // past the fitted surface's u range
      const g=golden(u=>dist(Fp(s,u,vb),P),Math.max(0,(k-1)/20000),Math.min(1,(k+1)/20000),60);nO++;
      if(!mo||g.f>mo.d)mo={d:g.f,u:g.x,dT:dT(tab[i])};if(g.f>1e-8)overO++;}
    console.log(`   other way (exact contact points to the row): ${nO} stations inside the u range, max ${e3(mo.d)} m at u=${mo.u.toExponential(3)} (${e3(mo.dT)} m from T), over 1e-8: ${overO}`);
    rows.push({vb,recs});
  }
  // radial: distance to the exact spine minus r, over the surface
  let mr={d:0},overR=0,nR=0;const usR=us.filter((x,i)=>i%2===0),radial=[];
  for(const u of usR)for(const v of [0,0.25,0.5,0.75,1]){const q=Fp(s,u,v),o=nearestOnCurve(q,'C'),d=Math.abs(o.d-r);nR++;radial.push({u,v,d,dT:dT(o.st),atEnd:o.atEnd});
    if(d>1e-8)overR++;if(d>mr.d)mr={d,u,v,dT:dT(o.st),atEnd:o.atEnd};}
  console.log(` radial |dist to exact spine - r|: ${nR} samples, max ${e3(mr.d)} m at u=${mr.u.toExponential(3)} v=${mr.v} (${e3(mr.dT)} m from T${mr.atEnd?', at the table end':''}); over 1e-8: ${overR}`);
  if(Tp)for(const [a,b] of [[0,5e-6],[5e-6,1e-4],[1e-4,Infinity]]){const g=radial.filter(x=>x.dT>=a&&x.dT<b);if(!g.length)continue;const m2=g.reduce((p,q)=>q.d>p.d?q:p);
    console.log(`    radial, stations ${e3(a)}..${e3(b)} m from T: ${g.length} samples, max ${e3(m2.d)} m at u=${m2.u.toExponential(3)} v=${m2.v}, over 1e-8: ${g.filter(x=>x.d>1e-8).length}`);}
  rows.radial=radial;
  fs.writeFileSync(f.file.replace(/\.json$/,'')+'.rows.json',JSON.stringify({rows,radial:rows.radial}));
}
console.log('\nlargest station residual in the refinement',e3(maxRes),'m; seconds',(Date.now()-t0)/1000);
