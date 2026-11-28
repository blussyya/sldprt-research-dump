// Part B, offset 6329 over B-surface 6328: is the offset nearly degenerate where edge 6075 ends?
// Measures, at u = 0 (edge 6075) and u = 1 (edge 6080) and several v (inside the range and in the
// extension down to edge 6075's end): the offset's area scale |Ou x Ov| / |Su x Sv| = (1 - d k1)(1 - d k2),
// from differenced offset points (no curvature formula), the principal radii of the (extended) basis,
// and the 3D length of the offset's and the basis's u-isoline. Control: the same area scale on a
// cylinder offset outward by d must be 1 + d/r.
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const off=M.faces.map(f=>f.surface).find(s=>s.node===6329),bas=off.basis,[[u0,u1],[v0,v1]]=G.surfaceRange(bas),d=bas.sense===-1?-off.d:off.d;
function scale(s,base,u,v){const hu=1e-6,hv=1e-9,P=(x,y)=>G.surfaceEval(s,x,y).p,B=(x,y)=>G.surfaceEval(base,x,y).p;
  const area=f=>G.norm(G.cross(G.mul(G.sub(f(u+hu,v),f(u-hu,v)),1/(2*hu)),G.mul(G.sub(f(u,v+hv),f(u,v-hv)),1/(2*hv))));return area(P)/area(B);}
function radii(s,u,v){const hu=1e-5,hv=1e-8,e=G.surfaceEval(s,u,v),n=G.unit(G.cross(e.du,e.dv)),P=(x,y)=>G.surfaceEval(s,x,y).p;
  const Suu=G.mul(G.add(G.sub(P(u+hu,v),G.mul(e.p,2)),P(u-hu,v)),1/(hu*hu)),Svv=G.mul(G.add(G.sub(P(u,v+hv),G.mul(e.p,2)),P(u,v-hv)),1/(hv*hv));
  const Suv=G.mul(G.sub(G.sub(P(u+hu,v+hv),P(u+hu,v-hv)),G.sub(P(u-hu,v+hv),P(u-hu,v-hv))),1/(4*hu*hv));
  const E=G.dot(e.du,e.du),F=G.dot(e.du,e.dv),Gm=G.dot(e.dv,e.dv),L=G.dot(Suu,n),Mm=G.dot(Suv,n),Nn=G.dot(Svv,n);
  const H=(E*Nn-2*F*Mm+Gm*L)/(2*(E*Gm-F*F)),K=(L*Nn-Mm*Mm)/(E*Gm-F*F),q=Math.sqrt(Math.max(0,H*H-K));return [H+q,H-q];}
const isoLen=(s,v)=>{let L=0,p=G.surfaceEval(s,u0,v).p;for(let i=1;i<=400;i++){const q=G.surfaceEval(s,u0+(u1-u0)*i/400,v).p;L+=G.dist(p,q);p=q;}return L;};
// control: cylinder r = 10 mm offset outward by d; scale must be 1 + d/r
{const cyl={type:'cylinder',p:[0,0,0],a:[0,0,1],x:[1,0,0],r:0.01,sense:1},oc={type:'offset',basis:cyl,d:0.004826};
  console.log('control: cylinder r 10 mm offset 4.826 mm: area scale',scale(oc,cyl,0.3,0.001).toFixed(6),'expected',(1+0.004826/0.01).toFixed(6));}
console.log('offset along natural normal by',d,'v range',v0,v1);
const vs=[v1,(v0+v1)/2,v0+1e-6,v0-1e-6,0.00725,0.0072,0.00715,0.00712,0.0071,0.00706,0.0070403551112623];
for(const v of vs){const row=['v',v.toFixed(7),v<v0?'(ext)':'     '];
  for(const u of [u0,u1]){const s=scale(off,bas,u,v),[k1,k2]=radii(bas,u,v);row.push('u='+u,'area scale',s.toFixed(4),'basis radii',(1/k1*1e3).toFixed(2)+'mm',(1/k2*1e3).toFixed(2)+'mm','1-d k:',(1-d*k1).toFixed(3),(1-d*k2).toFixed(3));}
  row.push('| u-isoline length: basis',(isoLen(bas,v)*1e3).toFixed(4)+'mm','offset',(isoLen(off,v)*1e3).toFixed(4)+'mm');console.log(row.join(' '));}
