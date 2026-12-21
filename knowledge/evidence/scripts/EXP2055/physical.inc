const scoped=JSON.parse(fs.readFileSync(process.env.CASES)).cases;
const manifest=JSON.parse(fs.readFileSync(process.env.FRAMES)).frames;
const train=Array.from(new Set(scoped.map(q=>q.h)));assert.equal(train.length,1);
const topology=JSON.parse(fs.readFileSync(process.env.TOPO));
const wanted=train[0],capture=new WeakMap(),parse=X.parse;
X.parse=(bytes,...args)=>{const g=parse(bytes,...args);capture.set(g,Buffer.from(bytes));return g;};
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
let result=null;
for(const f of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'))continue;
 const b=fs.readFileSync(path.join(ORI,f)),h=hash(b);if(h!==wanted)continue;
 const o=L.archive(b),q=proof.get(h),s=q.sel.selected;assert(s===0&&q.native.faces===529);
 const a={...o,names:o.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return o.read(n);}};
 const rec=L.sourceRows(a,{ids:[s]},false).get(s),graph=L.graphSections(rec,'native');
 assert(graph&&graph.M.faces.length===q.native.faces);
 const l=a.names.filter(n=>/LocalBodies$/i.test(n));assert.equal(l.length,1);
 const st=hash(a.read(l[0]));
 const submitted=[...rec.primary.slice(0,1).map(x=>['primary',x]),...rec.local.map(x=>['local',x])].filter(([,r])=>r.parsed);
 const physical=[];
 let j=0;
 for(const [kind,r] of submitted){
  const g=r.parsed,raw=capture.get(g);assert(raw&&g.terminated&&!g.error&&g.consumed===g.total);
  physical.push({kind,r,g,raw,offset:j,sha:hash(raw)});j+=g.nodes.reduce((m,n)=>Math.max(m,n.index),0);
 }
 result=scoped.map(z=>{
  const hits=physical.filter(p=>p.g.nodes.some(n=>n.index+p.offset===z.face&&n.type===14));
  assert.equal(hits.length,1);
  const [p]=hits;assert.equal(p.kind,'local');
  const {g,raw,offset,sha}=p, old=manifest.filter(f=>f.h===h&&f.streamDigest===st&&f.expandedDigest===sha&&f.config===s);
  assert.equal(old.length,1);
  const N=new Map(g.nodes.map(n=>[n.index,n])), sp=new Map(g.spans.map(t=>[t.node+':'+t.label,t]));
  function field(n,k,t){
   const x=sp.get(n.index+':'+n.name+'.'+k);
   assert(x&&x.kind===t&&x.start>=n.start&&x.end<=n.end&&raw.readInt16BE(n.start)===n.type);
   return x;
  }
  function num(n,k,t){
   const w={u:1,l:1,n:2,d:4}[t], f=field(n,k,t),a=[f.value].flat();
   assert(f.end-f.start===a.length*w);
   for(const [i,x]of a.entries()){
    const p=f.start+i*w,v=w===1?raw[p]:w===2?raw.readInt16BE(p):raw.readInt32BE(p);
    assert(t==='l'?(v===0||v===1)&&Boolean(v)===x:x===v);
   }
   return f.value;
  }
  function ref(n,k){
   const p=field(n,k,'p'),a=raw.readInt16BE(p.start),w=p.end-p.start;
   assert(a!==0&&w===(a>0?2:4));const x=a>0?a-1:raw.readInt16BE(p.start+2)*32767-a-1;
   assert.equal(x,n.values[k]);return N.get(x);
  }
  function vals(n,k,t='f'){const p=field(n,k,t),a=[p.value].flat(2);assert(p.end-p.start===a.length*8);
    for(const [i,x]of a.entries()){
     const di=p.start+8*i,v=raw.readDoubleBE(di);
     assert(x===null?raw.readBigUInt64BE(di)===0xc2bc928f996e0000n:Object.is(x,v));
    }
    return [p.start,p.end,raw.subarray(p.start,p.end).toString('hex')];
  }
  const f=N.get(z.face-offset), B0=N.get(z.body-offset),bs=ref(f,'surface'),ns=ref(bs,'nurbs');
  assert(bs?.name==='B_SURFACE'&&bs.index+offset===z.node&&ref(bs,'owner')===f);
  assert(ns?.name==='NURBS_SURF'&&ns.index+offset===z.nurbs&&B0?.name==='BODY'&&num(B0,'body_type','u')===1);
  const sh=ref(f,'shell'),rg=ref(sh,'region');assert(ref(rg,'body')===B0);
  const RR=ref(bs,'data');assert(RR?.name==='SURFACE_DATA');
  const V=ref(ns,'bspline_vertices');assert(V?.name==='BSPLINE_VERTICES');
  const rat=num(ns,'rational','l'),dim=num(ns,'vertex_dim','n');assert.equal(rat,z.rational);
  const axes=['u','v'].map((a,i)=>{
   const d=num(ns,a+'_degree','n'),n=num(ns,'n_'+a+'_vertices','d'),k=num(ns,'n_'+a+'_knots','d');
   const t=ref(ns,a+'_knots'),m=ref(ns,a+'_knot_mult');
   assert(t?.name==='KNOT_SET'&&m?.name==='KNOT_MULT'&&!num(ns,a+'_periodic','l'));
   const full=vals(t,'knots'),mult=num(m,'mult','n');
   const O=field(RR,'original_'+a+'int','i'),E=field(RR,'extended_'+a+'int','i');
   assert.equal(O.end-O.start,16);assert.equal(E.end-E.start,16);
   return {degree:d,vertices:n,knots:k,full,mult,original:raw.subarray(O.start,O.end).toString('hex'),
     extended:raw.subarray(E.start,E.end).toString('hex'),cell:z.clampedCell[i]};
  });
  function refs(n,k){
   const p=field(n,k,'p'),a=[p.value].flat();let i=p.start;
   for(const v of a){
    const x=raw.readInt16BE(i),n=x>0?2:4;assert(x!==0);
    assert.equal(v,x>0?x-1:raw.readInt16BE(i+2)*32767-x-1);i+=n;
   }
   assert(i===p.end);return a.map(i=>N.get(i));
  }
  const {fins}=topology.find(t=>t.face===z.face);
  const e0=fins.map(t=>{
   const F=N.get(t.fin-offset),e=ref(F,'edge'),opp=ref(F,'other'),L=ref(F,'loop');
   assert(ref(L,'face')===f&&e?.name==='EDGE'&&ref(F,'curve')===undefined&&opp?.name==='FIN');
   assert(ref(opp,'edge')===e&&ref(opp,'other')===F&&ref(opp,'curve')===undefined&&ref(e,'owner')===B0);
   const fc=ref(ref(opp,'loop'),'face'), ps=ref(fc,'surface');
   const c=ref(e,'curve');assert(c?.name===t.edgeType&&c.index+offset===t.edgeCurve);
   const V=[F,opp].map(x=>{
    const v=ref(x,'vertex'),q=ref(v,'point');
    assert(v?.name==='VERTEX'&&q?.name==='POINT'&&ref(v,'owner')===B0&&ref(q,'owner')===v);
    return [v.index,vals(q,'pvec','v')];
   });
   const e1={edge:e.index,fin:F.index,peer:opp.index,peerSurface:ps.name,owned:ref(c,'owner')===e,positions:V};
   if(c.name==='LINE')return {...e1,line:[vals(c,'pvec','v'),vals(c,'direction','v')]};
   assert(c.name==='INTERSECTION');
   const S=refs(c,'surface'),C=ref(c,'chart'),D=ref(c,'intersection_data');
   assert(S.length===2&&S.includes(bs)&&S.includes(ps)&&C?.name==='CHART'&&D?.name==='INTERSECTION_DATA');
   const code=num(D,'uv_type','u'), n=num(C,'chart_count','d'),xyz=vals(C,'hvec','h'),uv=vals(D,'values');
   assert(code===4&&xyz[1]-xyz[0]===24*n&&uv[1]-uv[0]===32*n);
   return {...e1,chart:C.index,data:D.index,count:n,slot:S.indexOf(bs),xyz,uv};
  });
  return {face:z.face,localFace:f.index,body:z.body,rawBody:B0.index,surface:bs.index,nurbs:ns.index,edgeData:e0,
   frame:old[0].frame,stream:old[0].stream,frameHash:sha,streamHash:st,axes,controls:vals(V,'vertices'),dim,rat};
 });
 break;
}
assert(result&&result.length===22);console.log(JSON.stringify(result));
