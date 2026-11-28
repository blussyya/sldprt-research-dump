// Online sample, no resolve. For claim 4:
//  (a) B_SURFACE SURFACE_DATA: how many record an extended interval different from the knot range, and
//      whether SP_CURVEs that run past the knot range stay inside the recorded extended interval
//  (b) the twist quirk: SP_CURVEs on a B-surface (or an offset of one) with points outside the range in
//      one parameter and outside by rounding (< 1e-12) in the other; how far the image moves when the
//      rounding excursion is snapped back to the range edge (the converter then applies its twist term)
// Control for (b): part B edge 6075 must show up with ~1e-4 m.
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online',files=[];
for(const y of fs.readdirSync(root).sort())if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)).sort())if(/\.sldprt$/i.test(f))files.push(path.join(root,y,f));
const T0=Date.now();let nB=0,nExt=0,nPast=0,nPastIn=0,nPastOut=0,quirk=[],pastOut=[];
for(const file of files){let B,M;try{B=S.readBrep(fs.readFileSync(file));M=N.build(B.parsed);}catch(err){continue;}
  const name=path.basename(file).slice(0,8),byIdx=new Map(B.parsed.nodes.map(n=>[n.index,n]));
  const dataOf=new Map(),dup=new Set();
  for(const n of B.parsed.nodes.filter(n=>n.name==='B_SURFACE')){nB++;const d=n.values.data&&byIdx.get(n.values.data);if(!d)continue;const v=d.values;
    if(v.extended_uint&&v.original_uint&&(v.extended_uint[0]!==v.original_uint[0]||v.extended_uint[1]!==v.original_uint[1]||v.extended_vint[0]!==v.original_vint[0]||v.extended_vint[1]!==v.original_vint[1]))nExt++;
    if(dataOf.has(n.values.node_id))dup.add(n.values.node_id);dataOf.set(n.values.node_id,v);}
  const seen=new Set();
  for(const e of M.edges.values())for(const k0 of [e.curve,...e.pcurves.map(p=>p.curve)]){const c=k0&&(k0.type==='trimmed'?k0.basis:k0);
    if(!c||c.type!=='spcurve'||seen.has(c))continue;seen.add(c);
    const bas=c.surface.type==='bspline'?c.surface:c.surface.type==='offset'&&c.surface.basis.type==='bspline'?c.surface.basis:null;if(!bas)continue;
    const [[u0,u1],[v0,v1]]=G.surfaceRange(bas),wu=bas.uPeriodic||bas.uClosed,wv=bas.vPeriodic||bas.vClosed,[ta,tb]=G.curveRange(c);
    let pu=0,pv=0,qu=Infinity,qv=Infinity,umin=Infinity,umax=-Infinity,vmin=Infinity,vmax=-Infinity,both=false;const K=128;
    for(let i=0;i<=K;i++){const q=G.curvePoint(c.c2,ta+(tb-ta)*i/K),ou=wu?0:Math.max(u0-q[0],q[0]-u1,0),ov=wv?0:Math.max(v0-q[1],q[1]-v1,0);
      umin=Math.min(umin,q[0]);umax=Math.max(umax,q[0]);vmin=Math.min(vmin,q[1]);vmax=Math.max(vmax,q[1]);
      pu=Math.max(pu,ou);pv=Math.max(pv,ov);if(ou>0&&ov>0){both=true;qu=Math.min(qu,ou);qv=Math.min(qv,ov);}}
    const past=pu>1e-9*(u1-u0)||pv>1e-9*(v1-v0);
    if(past){nPast++;const d=!dup.has(bas.node)&&dataOf.get(bas.node);
      if(d&&d.extended_uint){const inside=umin>=d.extended_uint[0]-1e-12&&umax<=d.extended_uint[1]+1e-12&&vmin>=d.extended_vint[0]-1e-12&&vmax<=d.extended_vint[1]+1e-12;
        if(inside)nPastIn++;else{nPastOut++;pastOut.push(name+' e'+e.id+' u '+umin.toExponential(3)+'..'+umax.toExponential(3)+' v '+vmin.toExponential(3)+'..'+vmax.toExponential(3)+' ext u '+d.extended_uint+' v '+d.extended_vint+' knots u '+u0+','+u1+' v '+v0+','+v1);}}}
    if(both&&Math.min(qu,qv)<1e-12){
      const snap=(x,lo,hi)=>Math.abs(x-lo)<1e-12?lo:Math.abs(x-hi)<1e-12?hi:x;let mv=0;
      for(let i=0;i<=K;i++){const q=G.curvePoint(c.c2,ta+(tb-ta)*i/K),a=G.surfaceEval(c.surface,q[0],q[1]).p,b=G.surfaceEval(c.surface,snap(q[0],u0,u1),snap(q[1],v0,v1)).p;mv=Math.max(mv,G.dist(a,b));}
      quirk.push({part:name,edge:e.id,surf:c.surface.type,move:mv,past:[pu,pv]});}
  }
}
console.log('B_SURFACEs',nB,'with an extended interval different from the original',nExt);
console.log('SP_CURVEs on B-surfaces (or their offsets) that run past the knot range',nPast,'; inside the recorded extended interval',nPastIn,'; outside it',nPastOut);
for(const s of pastOut.slice(0,12))console.log('  outside:',s);
console.log('curves outside in one parameter and by rounding (<1e-12) in the other at the same point:',quirk.length);
for(const q of quirk.sort((a,b)=>b.move-a.move).slice(0,20))console.log('  ',q.part,'edge',q.edge,q.surf,'image moves',q.move.toExponential(3),'when snapped; past range u',q.past[0].toExponential(2),'v',q.past[1].toExponential(2));
console.log('time',((Date.now()-T0)/1000).toFixed(0)+'s');
