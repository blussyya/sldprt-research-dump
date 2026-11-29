// The exact spine of blend 4584 right up to its T limit: stations along the fixed chord direction
// chart0 -> T, so the planes stay transversal where the offsets become tangent.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const fid=+(process.argv[2]||2664);
const b=L.face(fid).surface,sp=b.spine,C=S.twoOffsetsOf(sp,'ab'),T=sp.start.p,P0=sp.chart[0];
const D=g.unit(g.sub(T,P0));
// normals at T itself
const fa=g.footS(C.A.b,T,'ab',null,0.5),fb=g.footS(C.B.b,T,'ab',null,0.5);
console.log('T point: |dist-|d|| A',Math.abs(fa.d-0.002).toExponential(2),'B',Math.abs(fb.d-0.002).toExponential(2),'normal angle',Math.acos(Math.min(1,Math.abs(g.dot(fa.n,fb.n)))).toExponential(3));
let s=C.solve(P0,D,C.seedAt(P0)),prev=null;
const L0=g.dot(g.sub(T,P0),D);
const out=[];
for(let k=1;k<=4000;k++){
  const off=L0*(1-k/4000*1.02);   // station distance before T along D (goes slightly past T)
  const G=g.sub(T,g.mul(D,off));
  const seed=prev?s.x.map((z,i)=>2*z-prev[i]):s.x;
  const n=C.solve(G,D,seed);
  if(!(n.res<1e-14)){console.log('station',k,'off',off.toExponential(3),'no solution, res',n.res.toExponential(2));break;}
  prev=s.x;s=n;out.push({off,c:n.c,ang:Math.acos(Math.min(1,Math.abs(g.dot(n.na,n.nb)))),dT:g.dist(n.c,T)});
}
for(const k of [0,1000,2000,3000,3500,3800,3900,3950,3980,3990,3995,3999,4000,4010,4030,4050,4070,4079]){const o=out[k];if(o)console.log('k',k,'station before T',o.off.toExponential(3),'distance to T',o.dT.toExponential(3),'normal angle',o.ang.toExponential(3));}
let m={dT:Infinity};for(const o of out)if(o.dT<m.dT)m=o;console.log('closest station point to T:',m.dT.toExponential(3),'at station',m.off.toExponential(3),'angle',m.ang.toExponential(3));
require('fs').writeFileSync(__dirname+'/tend-'+fid+'.json',JSON.stringify(out.map(o=>({off:o.off,c:o.c,ang:o.ang}))));
