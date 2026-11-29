// Control for geo.js: inside the knot range it must agree with the converter's evaluator (a
// different implementation of the same B-spline), its derivatives with central differences, and
// at the range edge its extension must be continuous with the inside.
const g=require('./geo'),L=require('./load')();
const CG=require(L.R+'/src/geom/eval');
const surfs=[L.face(2664).surface.surfaces[0],L.face(2664).surface.surfaces[1],L.face(13171).surface.surfaces[0].basis,L.face(13171).surface.surfaces[1].surfaces[1]];
for(const s of surfs){const [[u0,u1],[v0,v1]]=g.range(s);let dp=0,dd=0,dfd=0,d2=0;
  for(let k=0;k<400;k++){const u=u0+(u1-u0)*Math.random(),v=v0+(v1-v0)*Math.random();
    const a=g.evalS(s,u,v,'ab'),b=CG.surfaceEval(s,u,v);dp=Math.max(dp,g.dist(a.p,b.p));dd=Math.max(dd,g.dist(a.su,b.du)*(u1-u0),g.dist(a.sv,b.dv)*(v1-v0));
    const hu=1e-5*(u1-u0),hv=1e-5*(v1-v0);
    if(u-hu>u0&&u+hu<u1&&v-hv>v0&&v+hv<v1){
      const fu=g.mul(g.sub(g.evalS(s,u+hu,v,'ab').p,g.evalS(s,u-hu,v,'ab').p),1/(2*hu));dfd=Math.max(dfd,g.dist(fu,a.su)*(u1-u0));
      const fuv=g.mul(g.sub(g.evalS(s,u,v+hv,'ab').su,g.evalS(s,u,v-hv,'ab').su),1/(2*hv));d2=Math.max(d2,g.dist(fuv,a.suv)*(u1-u0)*(v1-v0));}}
  // continuity across the v1 edge and the (u1,v1) corner
  const e=1e-9;let jump=0;for(const [u,v] of [[(u0+u1)/2,v1],[u1,(v0+v1)/2],[u1,v1],[u0,v0]]){
    const sgn=[u===u1?1:u===u0?-1:0,v===v1?1:v===v0?-1:0];
    const ins=g.evalS(s,u-sgn[0]*e*(u1-u0),v-sgn[1]*e*(v1-v0),'ab'),out=g.evalS(s,u+sgn[0]*e*(u1-u0),v+sgn[1]*e*(v1-v0),'ab');
    jump=Math.max(jump,g.dist(ins.p,out.p),g.dist(ins.su,out.su)*(u1-u0)*1e-6,g.dist(ins.sv,out.sv)*(v1-v0)*1e-6);}
  console.log('surface',s.node,'|p mine - converter|',dp.toExponential(2),'m; |d mine - converter|*range',dd.toExponential(2),'; |Su - FD|*range',dfd.toExponential(2),'; |Suv - FD|*ranges',d2.toExponential(2),'; edge/corner jump (p, 1e-6 x tangents)',jump.toExponential(2));
}
