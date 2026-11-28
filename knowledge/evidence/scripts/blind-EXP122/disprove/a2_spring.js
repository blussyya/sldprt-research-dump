// 5f8e9db3 edges where the scan's dense profile found a nearer foot than curveProject (edges 6, 272):
// is the nearer foot the right one? Compares main's ends, the seeded ends and the trim with the
// edge's other fin (an independent curve on the other face) and with the neighbouring edges at the vertex.
// node a2_spring.js [file-prefix] [edge ids...]
const R='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),F2=require(SEED+'/src/brep/fit'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online',pre=process.argv[2]||'5f8e9db3';
let file;for(const y of fs.readdirSync(root))if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)))if(f.startsWith(pre))file=path.join(root,y,f);
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const ids=process.argv.slice(3).map(Number);if(!ids.length)ids.push(6,272);
const len=(c,a,b,K=4000)=>{let L=0,p=G.curvePoint(c,a);for(let k=1;k<=K;k++){const q=G.curvePoint(c,a+(b-a)*k/K);L+=G.dist(p,q);p=q;}return L;};
for(const id of ids){const e=M.edges.get(id),V=v=>M.vertices.get(v);
  console.log('\n=== edge',id,'v',e.v,'sameSense',e.sameSense,'tolerant',e.tolerant,'edge tol',e.tolerance,'vertex tols',e.v.map(v=>V(v).tolerance),'|v0-v1|',G.dist(V(e.v[0]).p,V(e.v[1]).p).toExponential(3));
  const curves=[['edge',e.curve],...e.pcurves.map((pc,i)=>['fin'+i+' face '+pc.face+' ss '+pc.sameSense,pc.curve])];
  for(const [lab,k] of curves){const c=k.type==='trimmed'?k.basis:k;const [a,b]=G.curveRange(c);
    console.log(lab,k.type,k.type==='trimmed'?'t0 '+k.t0+' t1 '+k.t1+' basisSense '+k.basisSense:'',c.type,c.surface?c.surface.type:'','n',c.c2?c.c2.ctrl.length:'','range',a,b,'|C(a)-C(b)|',G.dist(G.curvePoint(c,a),G.curvePoint(c,b)).toExponential(3),'length',len(c,a,b).toExponential(6));
    for(const v of e.v){const p=V(v).p,r=G.curveProject(c,p);console.log('   vertex',v,'proj t',r.t.toFixed(9),'d',r.d.toExponential(3),'|C(a)-v|',G.dist(G.curvePoint(c,a),p).toExponential(3),'|C(b)-v|',G.dist(G.curvePoint(c,b),p).toExponential(3));}
    if(k.type==='trimmed')console.log('   trim span length',len(c,Math.min(k.t0,k.t1),Math.max(k.t0,k.t1)).toExponential(6));
  }
  const k=e.curve,c=k.type==='trimmed'?k.basis:k,p0=V(e.v[0]).p,p1=V(e.v[1]).p,vt=e.v.map(v=>V(v).tolerance||0);
  for(const [lab,FF] of [['main',F],['seed',F2]]){const r=FF.edgeCurve(e,c,p0,p1,{tolerance:1e-8,vertexTolerance:vt});
    const [x,y]=G.curveRange(r.curve);const Lf=len(r.curve,x,y);
    // independent: distance of the fitted curve's points to the other face surface(s)
    const faces=M.faces.filter(f=>f.loops.some(l=>l.coedges.some(co=>co.edge===id)));let worst=0;
    for(const f of faces)for(let j=0;j<=400;j++){const q=G.curvePoint(r.curve,x+(y-x)*j/400);try{worst=Math.max(worst,Math.abs(G.surfaceDistance(f.surface,q).d));}catch(err){}}
    // span chosen: re-run the projections the way spcurveEdge does
    console.log(lab,'fit error',r.error.toExponential(3),'fitted length',Lf.toExponential(6),'max dist to face surfaces',worst.toExponential(3),'start',G.curvePoint(r.curve,r.t0).map(v=>v.toFixed(7)).join(','),'end',G.curvePoint(r.curve,r.t1).map(v=>v.toFixed(7)).join(','));
  }
  // the other edges at each vertex: do they agree on where the vertex is?
  for(const v of e.v){const others=[...M.edges.values()].filter(x=>x.id!==id&&x.v&&x.v.includes(v));
    console.log(' vertex',v,'at',V(v).p.map(x=>x.toFixed(9)).join(','),'other edges',others.map(o=>o.id+':'+(o.curve.type==='trimmed'?'trim('+o.curve.basis.type+')':o.curve.type)).join(' '));}
}
