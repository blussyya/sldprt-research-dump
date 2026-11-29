// Where each converter tree puts the foot of spine 5689's end point (chart6 = end L) on offset4583
// (basis 4589): d5667a7 extends the corner without the a b term, ddbfd8f with it.
const SC='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/disprove126';
for(const R of [SC+'/d5667a7','/home/user/solidworks-converters']){
  const L=require('./load')(R),G=require(R+'/src/geom/eval');
  const sp=L.face(2664).surface.spine,X=sp.chart[6];
  for(const S of sp.surfaces){const b=S.basis,r=G.surfaceInverse(S,X),e=G.surfaceEval(S,r.u,r.v),[[u0,u1],[v0,v1]]=G.surfaceRange(b);
    const reg=(r.u<u0||r.u>u1?'u':'')+(r.v<v0||r.v>v1?'v':'');
    console.log(R.split('/').pop(),'offset of',b.node,'foot u',r.u.toFixed(6),'v',r.v.toFixed(6),'past',reg||'nothing','| |X - offset(u,v)|',G.dist(e.p,X).toExponential(2));}}
