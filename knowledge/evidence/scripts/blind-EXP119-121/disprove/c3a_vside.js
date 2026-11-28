// NOTE: the "section" rows below use the reader's pc.sameSense, which ignores the TRIMMED_CURVE basis sense and is wrong on 88 of 180 exact fins (c3d). Use c5c_trim.js part (1) instead; the "contact" rows are sense-free and stand.
// Claims 3 and 5: for every SP_CURVE fin on a blend, which support is at the fin's 2D v = 0 end?
// Sense-free for contact fins (v constant: both vertices on one contact). For section fins (v 0 -> 1)
// the end is found with the reader's fin sense. No fitting: vertex distances to the exact supports.
// usage: node c3a_vside.js [file]
const {load,FACE}=require('./lib');
const file=process.argv[2]||FACE;
const {M,G}=load(file);
const sid=s=>s.type+(s.node||'');
// distance from x to a support surface; a zero-radius blend support is the curve where its two supports
// meet, so a point on it is on both of them
function dsup(S,x,depth=0){
  if(S.type==='blend'){if(Math.abs(S.range[0])<1e-12&&Math.abs(S.range[1])<1e-12&&depth<3)return Math.max(...S.surfaces.map(q=>dsup(q,x,depth+1)));return NaN;}
  if(S.type==='blendBound')return NaN;
  return Math.abs(G.surfaceDistance(S,x).d);
}
const blendOf=new Map();const rows=[];
for(const e of M.edges.values()){if(!e.v)continue;
  for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type!=='spcurve'||k.surface.type!=='blend')continue;
    const b=k.surface,[a,z]=G.curveRange(k.c2),A=G.curvePoint(k.c2,a),Z=G.curvePoint(k.c2,z);
    let vs=[];for(let i=0;i<=32;i++)vs.push(G.curvePoint(k.c2,a+(z-a)*i/32)[1]);
    const vmin=Math.min(...vs),vmax=Math.max(...vs);
    const P=e.v.map(id=>M.vertices.get(id).p),d=P.map(x=>b.surfaces.map(S=>dsup(S,x)));
    const on=d.map(q=>q[0]<1e-6&&!(q[1]<1e-6)?0:q[1]<1e-6&&!(q[0]<1e-6)?1:(q[0]<1e-6&&q[1]<1e-6?'both':'none'));
    let kind,sup0=null;
    if(vmax-vmin<1e-3&&Math.min(vmin,1-vmax)<1e-2){kind='contact v='+((vmin+vmax)/2).toFixed(4);
      if(on[0]===on[1]&&(on[0]===0||on[0]===1))sup0=(vmin+vmax)/2<0.5?on[0]:1-on[0];}
    else if(vmin<0.01&&vmax>0.99&&Math.abs(Math.abs(A[1]-Z[1])-1)<0.02){kind='section';
      // curve start is at the edge's first vertex when the fin's curve runs along the edge
      const startV=pc.sameSense?0:1,vStart=A[1];const s=on[startV];
      if(s===0||s===1)sup0=vStart<0.5?s:1-s;}
    else kind='other v '+vmin.toFixed(3)+'..'+vmax.toFixed(3);
    rows.push({e:e.id,face:pc.face,blend:b.node,kind,on,sup0,d:d.map(q=>q.map(x=>x.toExponential(1)).join('/')).join(' | ')});
    blendOf.set(b.node,b);}}
for(const r of rows)console.log('edge',r.e,'fin face',r.face,'blend',r.blend,r.kind,'vertex on support',JSON.stringify(r.on),'-> support at v=0:',r.sup0,' d(v0)|d(v1):',r.d);
console.log('\nper blend: support index at Parasolid v=0 (from each fin)');
const by=new Map();for(const r of rows){if(!by.has(r.blend))by.set(r.blend,[]);by.get(r.blend).push(r.sup0);}
let agree=0,disagree=0;const tally={};
for(const [n,l] of by){const b=blendOf.get(n),k=l.filter(x=>x!==null);const u=[...new Set(k)];if(u.length===1)agree++;else if(u.length>1)disagree++;
  const key='type '+b.blendType+' r0 '+Math.sign(b.range[0])+' r1 '+Math.sign(b.range[1])+' senses '+b.senses.join(',');
  if(u.length===1){tally[key]=tally[key]||{0:0,1:0};tally[key][u[0]]++;}
  console.log('blend',n,'type',b.blendType,'range',b.range.join(','),'senses',b.senses.join(','),'spineSense',b.spineSense,'supports',b.surfaces.map(sid).join(' & '),'-> v=0 at support',JSON.stringify(l));}
console.log('\nblends with one answer',agree,'with conflicting answers',disagree);
console.log('tally of v=0 support by (type, range signs, senses):',JSON.stringify(tally,null,0));
