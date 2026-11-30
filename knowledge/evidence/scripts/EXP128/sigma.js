// EXP-128 (NQ-076): which length is Parasolid's blend u measured in? For each SP_CURVE edge end on the
// given blends: u, then (u - base_parameter) / base_scale against candidate lengths from chart point 0
// to the vertex's spine station: the spine's arc length (s), the arc length of each contact curve
// (c0, c1, the converter's exact contacts), and the chart polyline's chord length to that station.
// CONV picks the converter. usage: node sigma.js <part> <blend node ids...>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const parsed=S.readBrep(fs.readFileSync(process.argv[2])).parsed,M=N.build(parsed),want=new Set(process.argv.slice(3).map(Number));
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],nrm=a=>Math.hypot(...a);
const chartNode=new Map();for(const n of parsed.nodes)if(n.type===40)chartNode.set(n.values.hvec,n.values);
const by=new Map();
for(const e of M.edges.values()){let c=e.curve,tr=null;if(c.type==='trimmed'){tr=c;c=c.basis;}if(c.type!=='spcurve'||c.surface.type!=='blend'||!want.has(c.surface.node)||!e.v||e.v[0]==null)continue;
  if(!by.has(c.surface))by.set(c.surface,[]);by.get(c.surface).push({e,c,tr});}
for(const [b,list] of by){const k0=b.spine.type==='trimmed'?b.spine.basis:b.spine,ch=chartNode.get(k0.chart),P=k0.chart,sp=F.spineOf(b,1e-8).curve;
  const tOf=P.map(p=>G.curveProject(sp,p).t),cache=[new Map(),new Map()];
  const lens=(a,z)=>{const n=Math.max(50,Math.ceil(Math.abs(z-a)*4000));let s=0,c0=0,c1=0,pr=G.curvePoint(sp,a),q0=F.contact(b,0,pr,cache[0]),q1=F.contact(b,1,pr,cache[1]);
    for(let i=1;i<=n;i++){const x=G.curvePoint(sp,a+(z-a)*i/n),y0=F.contact(b,0,x,cache[0]),y1=F.contact(b,1,x,cache[1]);s+=nrm(sub(x,pr));c0+=nrm(sub(y0,q0));c1+=nrm(sub(y1,q1));pr=x;q0=y0;q1=y1;}return {s,c0,c1};};
  console.log(`blend ${b.node} r ${Math.abs(b.range[0])}: base_parameter ${ch.base_parameter} base_scale ${ch.base_scale}`);
  for(const {e,c,tr} of list){const [a,z]=tr?[tr.t0,tr.t1]:G.curveRange(c.c2),E=[G.curvePoint(c.c2,a),G.curvePoint(c.c2,z)];
    let V=e.v.map(v=>M.vertices.get(v).p);if(tr&&tr.p0&&nrm(sub(tr.p0,V[1]))<nrm(sub(tr.p0,V[0])))V=[V[1],V[0]];
    for(let j=0;j<2;j++){const t=G.curveProject(sp,V[j]).t,L=lens(tOf[0],t);let i=0;while(i<P.length-2&&tOf[i+1]<t)i++;
      let chord=0;for(let m=0;m<i;m++)chord+=nrm(sub(P[m+1],P[m]));const segArc=lens(tOf[i],tOf[i+1]).s,inArc=lens(tOf[i],t).s;chord+=nrm(sub(P[i+1],P[i]))*inArc/segArc;
      const sig=(E[j][0]-ch.base_parameter)/ch.base_scale,f=x=>`${x.toExponential(7)} (${(sig-x).toExponential(2)})`;
      console.log(`  edge ${e.displayId} end ${j}: sigma ${sig.toExponential(7)} | spine ${f(L.s)} | contact0 ${f(L.c0)} | contact1 ${f(L.c1)} | chart chord ${f(chord)}`);}}}
