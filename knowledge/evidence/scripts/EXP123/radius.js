// EXP-123: a support's radius of curvature along u and v at given (u, v), and the distance of a spine
// point from it, on the side of the normal it lies (convex side: the spine point is on the side the
// surface curves away from). usage: node radius.js <part> <face id> <support> <spine t> <u> <v>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const [file,fid,si,ts,us,vs]=process.argv.slice(2),M=N.build(S.readBrep(fs.readFileSync(file)).parsed),b=M.faces.find(x=>x.id===+fid).surface,s=b.surfaces[+si];
const sp=F.spineOf(b,1e-8).curve,p=G.curvePoint(sp,+ts),u=+us,v=+vs,e=G.bsplineSurface(s,u,v),n=G.unit(G.cross(e.du,e.dv)),h=1e-6;
const nrm=(u,v)=>{const f=G.bsplineSurface(s,u,v);return G.unit(G.cross(f.du,f.dv));};
console.log(`foot (${u}, ${v}): ${G.dist(e.p,p).toExponential(4)} m from the spine point at t ${ts}`);
for(const [k,dir] of [['u',[1,0]],['v',[0,1]]]){const n1=nrm(u+h*dir[0],v+h*dir[1]),n0=nrm(u-h*dir[0],v-h*dir[1]),T=dir[0]?e.du:e.dv,len=G.norm(T)*2*h;
  const S2=G.mul(G.sub(G.bsplineSurface(s,u+h*dir[0],v+h*dir[1])[dir[0]?'du':'dv'],G.bsplineSurface(s,u-h*dir[0],v-h*dir[1])[dir[0]?'du':'dv']),1/(2*h));
  const kn=G.dot(S2,n)/G.dot(T,T),side=Math.sign(G.dot(G.sub(p,e.p),n));
  console.log(`along ${k}: radius ${(len/G.dist(n1,n0)*1e3).toFixed(4)} mm, normal curvature ${kn.toFixed(2)} /m; spine point on the ${side*kn<0?'convex':'concave'} side`);}
