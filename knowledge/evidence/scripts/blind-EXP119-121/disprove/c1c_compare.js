// Claim 1: are the spines fitted before (894360c) and after (ab2214a) the same curve?
// Control points, knots, and the distance between the curves at 20001 parameters.
const SP=require('path').join(__dirname,'data');
const G=require('./conv-ab2214a/src/geom/eval');
const o=JSON.parse(require('fs').readFileSync(SP+'/c1_old.json')),n=JSON.parse(require('fs').readFileSync(SP+'/c1_new.json'));
for(const k of ['A','C']){const a=o[k],b=n[k];
  let dc=0;for(let i=0;i<Math.min(a.ctrl.length,b.ctrl.length);i++)dc=Math.max(dc,G.dist(a.ctrl[i],b.ctrl[i]));
  let dk=0;for(let i=0;i<Math.min(a.knots.length,b.knots.length);i++)dk=Math.max(dk,Math.abs(a.knots[i]-b.knots[i]));
  let dp=0,dn=0;const N=20000;for(let i=0;i<=N;i++){const t=i/N;dp=Math.max(dp,G.dist(G.curvePoint(a,t),G.curvePoint(b,t)));}
  // and geometric distance: old curve points projected on the new curve (every 20th point)
  for(let i=0;i<=N;i+=20){const p=G.curvePoint(a,i/N);dn=Math.max(dn,G.curveProject(b,p).d);}
  console.log(k==='A'?'spine of blend 15480 (curve 16795)':'spine of blend 15483 (curve 16794)','ctrl',a.ctrl.length,b.ctrl.length,'max ctrl diff',dc.toExponential(2),'max knot diff',dk.toExponential(2),'| same-parameter distance max',dp.toExponential(2),'| old->new curve distance max',dn.toExponential(2));}
console.log('times ms old',o.tA,o.tC,'new',n.tA,n.tC,'speedup 15480',(o.tA/n.tA).toFixed(2));
