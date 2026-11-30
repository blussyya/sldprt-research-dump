// EXP-128 (NQ-076): Parasolid's u on a rolling-ball blend against its spine's CHART. For each blend
// with SP_CURVE edges: the spine's chart fields (base_parameter, base_scale, chart_count, the number of
// chart points, its limits), then for each SP_CURVE edge end, the 2D u there (the trimmed range's end
// of the fin's 2D curve), and where its vertex sits along the spine: the foot's arc length s from
// chart point 0, and its chart position k = segment index + fraction of that segment's arc length.
// Tests u = base_parameter + base_scale * k and u against s. CONV picks the converter.
// usage: node uchart.js <part> [blend node ids...]
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const parsed=S.readBrep(fs.readFileSync(process.argv[2])).parsed,M=N.build(parsed),want=new Set(process.argv.slice(3).map(Number));
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],nrm=a=>Math.hypot(...a);
const chartNode=new Map();for(const n of parsed.nodes)if(n.type===40)chartNode.set(n.values.hvec,n.values);
const raw=s=>s&&s.type==='blend'&&Math.abs(Math.abs(s.range[0])-Math.abs(s.range[1]))<1e-12&&Math.abs(s.range[0])>0;
const by=new Map();
for(const e of M.edges.values()){let c=e.curve,tr=null;if(c.type==='trimmed'){tr=c;c=c.basis;}if(c.type!=='spcurve'||!raw(c.surface)||!e.v||e.v[0]==null)continue;
  const b=c.surface;if(want.size&&!want.has(b.node))continue;if(!by.has(b))by.set(b,[]);by.get(b).push({e,c,tr});}
for(const [b,list] of by){const k0=b.spine.type==='trimmed'?b.spine.basis:b.spine;if(k0.type!=='intersection'){console.log('blend',b.node,'spine',k0.type);continue;}
  const ch=chartNode.get(k0.chart),P=k0.chart,sp=F.spineOf(b,1e-8).curve;
  // arc length along the fitted spine at each chart point (the fit passes through them)
  const tOf=P.map(p=>G.curveProject(sp,p).t),len=(a,z)=>{let L=0,pr=G.curvePoint(sp,a);for(let i=1;i<=200;i++){const q=G.curvePoint(sp,a+(z-a)*i/200);L+=nrm(sub(q,pr));pr=q;}return L;};
  const sAt=[0];for(let i=1;i<P.length;i++)sAt.push(sAt[i-1]+len(tOf[i-1],tOf[i]));
  console.log(`blend ${b.node} r ${Math.abs(b.range[0])} spine sense ${b.spine.sense||''}: base_parameter ${ch.base_parameter} base_scale ${ch.base_scale} chart_count ${ch.chart_count} points ${P.length} chordal ${ch.chordal_error} angular ${ch.angular_error} parameter_error ${JSON.stringify(ch.parameter_error)}`);
  console.log('  chart arc lengths from point 0:',sAt.map(x=>x.toExponential(6)).join(' '));
  console.log('  limits:',['start','end'].map(k=>k0[k]?k0[k].type+' '+JSON.stringify(k0[k].hvec.map(v=>v.map(x=>+x.toFixed(9)))):'none').join(' | '));
  for(const {e,c,tr} of list){const [a,z]=tr?[tr.t0,tr.t1]:G.curveRange(c.c2),E=[G.curvePoint(c.c2,a),G.curvePoint(c.c2,z)];
    let V=e.v.map(v=>M.vertices.get(v).p);if(tr&&tr.p0&&nrm(sub(tr.p0,V[1]))<nrm(sub(tr.p0,V[0])))V=[V[1],V[0]];
    const out=V.map((p,j)=>{const t=G.curveProject(sp,p).t;let i=0;while(i<P.length-2&&tOf[i+1]<t)i++;const s=sAt[i]+len(tOf[i],t)*(t>=tOf[i]?1:-1),seg=sAt[i+1]-sAt[i],k=i+(s-sAt[i])/seg;
      return {u:E[j][0],s,k,pred:ch.base_parameter+ch.base_scale*k};});
    console.log(`  edge ${e.displayId}: `+out.map(o=>`u ${o.u.toFixed(9)} s ${o.s.toExponential(6)} k ${o.k.toFixed(6)} base+scale*k ${o.pred.toFixed(9)}`).join(' | '));}}
