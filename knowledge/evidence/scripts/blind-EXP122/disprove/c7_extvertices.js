// Online sample, no resolve: SP_CURVEs on a B-surface or an offset of one that run past the knot
// range (into the extension). How far is each of the edge's vertices from the curve's image as the
// converter evaluates it (tangent extension with the twist term), against the vertex's tolerance?
// Also with the 2D curve's rounding excursions (< 1e-12) snapped to the range edge.
// Control: curves of the same kind that stay inside the range, same measurement.
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online',files=[];
for(const y of fs.readdirSync(root).sort())if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)).sort())if(/\.sldprt$/i.test(f))files.push(path.join(root,y,f));
const T0=Date.now(),past=[],inside=[];
for(const file of files){let M;try{M=N.build(S.readBrep(fs.readFileSync(file)).parsed);}catch(err){continue;}
  const name=path.basename(file).slice(0,8);
  for(const e of M.edges.values()){if(!e.v)continue;
    const ks=[e.curve,...e.pcurves.map(p=>p.curve)];for(let ki=0;ki<ks.length;ki++){const k0=ks[ki],c=k0&&(k0.type==='trimmed'?k0.basis:k0);
      if(!c||c.type!=='spcurve')continue;if(ki===0&&e.tolerant)continue;   // a tolerant edge's curve is its first fin: counted once, as the fin
      const bas=c.surface.type==='bspline'?c.surface:c.surface.type==='offset'&&c.surface.basis.type==='bspline'?c.surface.basis:null;if(!bas)continue;
      const [[u0,u1],[v0,v1]]=G.surfaceRange(bas),wu=bas.uPeriodic||bas.uClosed,wv=bas.vPeriodic||bas.vClosed,[ta,tb]=G.curveRange(c);
      let po=0;for(let i=0;i<=64;i++){const q=G.curvePoint(c.c2,ta+(tb-ta)*i/64);po=Math.max(po,wu?0:Math.max(u0-q[0],q[0]-u1,0)/(u1-u0),wv?0:Math.max(v0-q[1],q[1]-v1,0)/(v1-v0));}
      const isPast=po>1e-9;if(!isPast&&inside.length>=2000)continue;
      const snapC={...c,c2:{...c.c2,ctrl:c.c2.ctrl.map(q=>[Math.abs(q[0]-u0)<1e-12?u0:Math.abs(q[0]-u1)<1e-12?u1:q[0],Math.abs(q[1]-v0)<1e-12?v0:Math.abs(q[1]-v1)<1e-12?v1:q[1],q[2]])}};
      for(const v of e.v){const V=M.vertices.get(v),d=G.curveProject(c,V.p).d,ds=isPast?G.curveProject(snapC,V.p).d:d;
        (isPast?past:inside).push({part:name,edge:e.id,v,surf:c.surface.type,d,ds,tol:Math.max(V.tolerance||0,e.tolerance||0),po});}}}}
const sum=(L,lab)=>{const over=L.filter(x=>x.d>1e-8),overTol=L.filter(x=>x.d>Math.max(x.tol,1e-8));
  console.log(lab,'vertex-curve pairs',L.length,'over 1e-8',over.length,'over max(tolerance, 1e-8)',overTol.length);
  for(const x of overTol.slice(0,12))console.log('   ',x.part,'edge',x.edge,'vertex',x.v,x.surf,'d',x.d.toExponential(3),'snapped',x.ds.toExponential(3),'tol',x.tol.toExponential(3),'past range (relative)',x.po.toExponential(2));};
sum(inside,'control, curves inside the range:');sum(past,'curves running past the knot range:');
const ps=past.filter(x=>x.d>1e-8).sort((a,b)=>b.d-a.d);for(const x of ps.slice(0,15))console.log('  past, over 1e-8:',x.part,'edge',x.edge,'vertex',x.v,x.surf,'d',x.d.toExponential(3),'snapped',x.ds.toExponential(3),'tol',x.tol.toExponential(3));
console.log('time',((Date.now()-T0)/1000).toFixed(0)+'s');
