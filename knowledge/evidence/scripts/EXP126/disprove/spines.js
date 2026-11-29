// Build the exact spines (and crease) used as references, in the surfaces' own parameters.
//   spine4584(L), spine15904(L): two 2 mm offsets of B-surfaces
//   crease15482(L): offset15921 (15923 by 2 mm) x bspline15500
//   spine15483(L): offset15478 (15506 by 1.5 mm) and 2 mm from the crease
// Signs of the offsets come from Parasolid's own chart points (their signed distance from the basis).
const g=require('./geo'),X=require('./exact');
function signedOffset(b,d,chart,mode){const f=g.footS(b,chart[Math.floor(chart.length/2)],mode||'ab',null,0.5);
  const s=Math.sign(f.signed)*Math.abs(d);if(Math.abs(Math.abs(f.signed)-Math.abs(d))>1e-9)throw Error('chart point not at |d| from basis '+b.node+': '+f.signed);return s;}
function twoOffsetsOf(curve,mode){const [A,B]=curve.surfaces.map(q=>q.type==='offset'?{b:q.basis,d:q.d}:{b:q,d:0});
  return X.twoOffsets({b:A.b,s:A.d?signedOffset(A.b,A.d,curve.chart,mode):0},{b:B.b,s:B.d?signedOffset(B.b,B.d,curve.chart,mode):0},mode);}
// march a twoOffsets/offsetCrease curve from p0 to p1 (both near the curve)
function polyline(C,p0,p1,h,seed){
  const d0=g.unit(g.sub(p1,p0));
  let s=C.solve(p0,d0,seed||C.seedAt(p0));
  let T=C.tangent(s);if(g.dot(T,d0)<0)T=g.mul(T,-1);
  s=C.solve(p0,T,s.x);
  return X.march(C,s,T,h,p1);
}
module.exports={signedOffset,twoOffsetsOf,polyline};
