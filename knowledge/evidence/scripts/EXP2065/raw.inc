const roster=JSON.parse(fs.readFileSync(process.env.ROSTER)); const all=JSON.parse(fs.readFileSync(process.env.CASES)).cases.filter(t=>roster.some(r=>r.h===t.h)),capture=new WeakMap(),parse=X.parse;
X.parse=(b,...args)=>{const g=parse(b,...args);capture.set(g,Buffer.from(b));return g;};
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const out=[],seen=new Set();
for(const [mode,root] of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),targets=all.filter(x=>x.mode===mode&&x.h===h);
 if(!targets.length||seen.has(h))continue;seen.add(h);
 const q=proof.get(h),o=L.archive(raw),names=o.names.filter(n=>safe.test(n));
 const a={...o,names,read(n){assert(safe.test(n));return o.read(n);}};
 assert(q.sel.selected!==null);
 const r=L.sourceRows(a,{ids:[q.sel.selected]},false).get(q.sel.selected),g=L.graphSections(r,'native');
 assert(g&&g.M.faces.length===q.native.faces);
 const source=[...r.primary.slice(0,1).map(x=>['primary',x]),...r.local.map(x=>['local',x])].filter(([t,x])=>x.parsed);
 let j=0;const frames=[];
 for(const [kind,r0]of source){
  const x=r0.parsed,b=capture.get(x);assert(b&&x.terminated&&!x.error&&x.total===x.consumed);
  frames.push({kind,x,b,offset:j,sha:hash(b)});
  j+=x.nodes.reduce((m,n)=>Math.max(m,n.index),0);
 }
 for(const t of targets){
  const [rec,...other]=frames.filter(f=>f.x.nodes.some(n=>n.index+f.offset===t.face&&n.type===14));assert(rec&&!other.length);
  const {x,b,offset,sha,kind}=rec, N=new Map(x.nodes.map(n=>[n.index,n])), spans=new Map(x.spans.map(z=>[z.node+':'+z.label,z]));
  const select=(n,key,type)=>{
   const p=spans.get(n.index+':'+n.name+'.'+key);
   assert(p&&p.kind===type&&p.start>=n.start&&p.end<=n.end&&b.readInt16BE(n.start)===n.type);
   return p;
  };
  function refs(n,k){
   const p=select(n,k,'p'),a0=[p.value].flat(),rs=[];let pos=p.start;
   for(const x of a0){
    const z=b.readInt16BE(pos);assert(z!==0);const w=z>0?2:4, v=z>0?z-1:b.readInt16BE(pos+2)*32767-z-1;
    assert(v===x);rs.push(N.get(v));pos+=w;
   }
   assert(pos===p.end);return rs;
  }
  const ref=(n,k)=>refs(n,k)[0];
  function word(n,k,t){
   const p=select(n,k,t),vs=[p.value].flat(),w={u:1,l:1,n:2,d:4}[t];
   assert(p.end-p.start===vs.length*w);
   for(const [i,x]of vs.entries()){
    const j=p.start+w*i,r=w===1?b[j]:w===2?b.readInt16BE(j):b.readInt32BE(j);
    assert(t==='l'?(r===0||r===1)&&Boolean(r)===x:r===x);
   }
   return p.value;
  }
  function vals(n,k,t){
   const p=select(n,k,t),v=[p.value].flat(2);assert(p.end-p.start===v.length*8);
   for(const [i,y]of v.entries()){
    const off=p.start+8*i;
    assert(y===null?b.readBigUInt64BE(off)===0xc2bc928f996e0000n:Object.is(y,b.readDoubleBE(off)));
   }
   return [p.start,p.end,b.subarray(p.start,p.end).toString('hex')];
  }
  const F=N.get(t.face-offset),bs=ref(F,'surface'),ns=ref(bs,'nurbs'),D=ref(bs,'data');
  assert(ns?.name==='NURBS_SURF'&&bs?.name==='B_SURFACE'&&D?.name==='SURFACE_DATA'&&
         ns.index+offset===t.nurbs&&bs.index+offset===t.node);
  const O=ref(bs,'owner'), V=ref(ns,'bspline_vertices');assert(V?.name==='BSPLINE_VERTICES'&&O?.name==='FACE'&&ref(O,'surface')===bs);
  const B0=N.get(t.body-offset),SH=ref(F,'shell'),RG=ref(SH,'region');assert(ref(RG,'body')===B0);
  const axes=['u','v'].map((a,i)=>{
   const d=word(ns,a+'_degree','n'),n=word(ns,'n_'+a+'_vertices','d'),nk=word(ns,'n_'+a+'_knots','d');
   const closed=word(ns,a+'_closed','l'),periodic=word(ns,a+'_periodic','l'),m=ref(ns,a+'_knot_mult'),k=ref(ns,a+'_knots');
   assert(k?.name==='KNOT_SET'&&m?.name==='KNOT_MULT');
   assert(t.axes[i].periodic===periodic&&t.axes[i].closed===closed&&t.axes[i].degree===d&&t.axes[i].n===n);
   return {degree:d,n,nKnots:nk,closed,periodic,knots:vals(k,'knots','f'),mult:word(m,'mult','n'),
           original:vals(D,'original_'+a+'int','i'),extended:vals(D,'extended_'+a+'int','i')};
  });
  const dim=word(ns,'vertex_dim','n'),rat=word(ns,'rational','l');assert(dim===(rat?4:3));
  const target=roster.find(a=>a.h===h).source.find(z=>z.face===t.face);
  function tr(p,support){
   if(!p||p.name!=='TRIMMED_CURVE')return null;
   const sp=ref(p,'basis_curve');if(sp?.name!=='SP_CURVE'||ref(sp,'surface')!==support)return null;
   const cv=ref(sp,'b_curve'),n=ref(cv,'nurbs');
   assert(cv?.name==='B_CURVE'&&n?.name==='NURBS_CURVE');
   const c=ref(n,'bspline_vertices'),k=ref(n,'knots'),m=ref(n,'knot_mult');
   assert(c?.name==='BSPLINE_VERTICES'&&k?.name==='KNOT_SET'&&m?.name==='KNOT_MULT');
   return {trim:p.index,sp:sp.index,c2:cv.index,ns:n.index,param:[vals(p,'parm_1','f'),vals(p,'parm_2','f')],
      trimPoints:[vals(p,'point_1','v'),vals(p,'point_2','v')], controls:vals(c,'vertices','f'),
      degree:word(n,'degree','n'),nVerts:word(n,'n_vertices','d'),nKnots:word(n,'n_knots','d'),dim:word(n,'vertex_dim','n'),
      rational:word(n,'rational','l'),periodic:word(n,'periodic','l'),knots:vals(k,'knots','f'),mult:word(m,'mult','n')};
  }
  const fcases=target.loops.flatMap(l=>l.fins).filter(f=>f.aux?.actualOwnSurface);
  const trims=fcases.map(v=>{
   const f=N.get(v.i-offset),p=ref(f,'other'),e=ref(f,'edge');
   assert(ref(p,'other')===f&&ref(p,'edge')===e&&ref(ref(f,'loop'),'face')===F&&ref(e,'owner')===B0);
   const otherFace=ref(ref(p,'loop'),'face'),other=ref(otherFace,'surface');
   assert(other?.name===v.peerSurface&&(other.name==='PLANE'||other.name==='CYLINDER'));
   const vertices=[p,f].map(x=>{const v=ref(x,'vertex');if(!v)return null;
    const P=ref(v,'point');assert(P?.name==='POINT'&&ref(P,'owner')===v&&ref(v,'owner')===B0);
    return [v.index,vals(P,'pvec','v')];
   });
   const aux=ref(f,'curve'), paux=ref(p,'curve');assert(ref(aux,'owner')===f);
   assert(ref(e,'curve')===undefined);
   const trim=tr(aux,bs);assert(trim&&trim.trim+offset===v.aux.raw[0]);
   const peer=other.name==='PLANE'?['PLANE',vals(other,'pvec','v'),vals(other,'normal','v')]:
      ['CYLINDER',vals(other,'pvec','v'),vals(other,'axis','v'),vals(other,'radius','f')];
   return {edge:e.index,fin:f.index,peerFin:p.index,peerFace:otherFace.index,peerSurface:other.index,
      peer,vertices,trim,peerTrim:tr(paux,other)};
  });
  out.push({h,code:q.code,cfg:q.sel.selected,kind,sourceHash:sha,face:t.face,rawFace:F.index,rawBody:B0.index,rawOwner:O.index,trims,
            surface:bs.index,nurbs:ns.index,dim,rat,axes,controls:vals(V,'vertices','f')});
 }
}
assert(out.length===all.length);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face)));
