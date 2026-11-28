// Claim 1: compare the spines two runs of claim1_spine.js produced: knots, control points, and the
// distance between the curves (each sample of one projected onto the other).
// Control: a curve against itself moved by 1e-12 m must read 1e-12.
// usage: node claim1_compare.js a.json b.json
const G=require('/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/conv-ab2214a/src/geom/eval');
const fs=require('fs'),A=JSON.parse(fs.readFileSync(process.argv[2])),B=JSON.parse(fs.readFileSync(process.argv[3]));
const curve=k=>({type:'bspline',degree:k.degree,knots:k.knots,ctrl:k.ctrl,weights:null,closed:false});
function nearest(c,q,t){const [a,b]=G.curveRange(c);for(let it=0;it<60;it++){const e=G.bsplineCurve(c,t),dd=G.dot(e.d,e.d);if(!dd)break;const nt=Math.min(b,Math.max(a,t+G.dot(G.sub(q,e.p),e.d)/dd));if(Math.abs(nt-t)<1e-17)break;t=nt;}return t;}
function curveDist(c1,c2,n){let m=0;const [a,b]=G.curveRange(c1),[a2,b2]=G.curveRange(c2);
  for(let k=0;k<=n;k++){const t=a+(b-a)*k/n,q=G.bsplineCurve(c1,t).p;let best=Infinity,bt=0;
    for(let j=0;j<=200;j++){const s=a2+(b2-a2)*j/200,d=G.dist(G.bsplineCurve(c2,s).p,q);if(d<best){best=d;bt=s;}}
    const s=nearest(c2,q,bt);m=Math.max(m,G.dist(G.bsplineCurve(c2,s).p,q));}
  return m;}
for(const key of ['spine','spine15480','spine15482']){const a=A[key],b=B[key];if(!a||!b){console.log(key,'missing in one run');continue;}
  const same=a.ctrl.length===b.ctrl.length&&a.knots.length===b.knots.length;
  let dk=same?Math.max(...a.knots.map((x,i)=>Math.abs(x-b.knots[i]))):null,dc=same?Math.max(...a.ctrl.map((p,i)=>G.dist(p,b.ctrl[i]))):null;
  const ca=curve(a),cb=curve(b);
  console.log(key,'ctrl',a.ctrl.length,b.ctrl.length,'max knot diff',dk,'max ctrl diff (m)',dc,'curve distance a->b',curveDist(ca,cb,2000),'b->a',curveDist(cb,ca,2000));
}
const a=A.spine,ca=curve(a),moved=curve({...a,ctrl:a.ctrl.map(p=>G.add(p,[0,0,1e-12]))});
console.log('control: spine vs itself',curveDist(ca,ca,500),'vs itself moved 1e-12 m in z',curveDist(ca,moved,500),'(<= 1e-12, = 1e-12 where the tangent is normal to z)');
console.log('times: a',A.ms,'ms wall',A.cpuS,'s cpu; b',B.ms,'ms wall',B.cpuS,'s cpu; errors',A.spineError,B.spineError);
