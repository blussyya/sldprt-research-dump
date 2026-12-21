const batch=JSON.parse(fs.readFileSync(MAN)), set=new Map(batch.map(r=>[r.membership.h,r])),out=[];
for(const name of fs.readdirSync(FIX,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,name)),h=hash(raw),w=set.get(h);
 if(!w)continue;
 set.delete(h);const q=w.membership;
 const A=L.archive(raw),pick=n=>{const k=A.exact(n);return k?A.read(k).toString('base64'):null;};
 const cfg=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:pick('CMgr'),header:pick('CMgrHdr2')}})
 }))[h]);assert.deepEqual(cfg,q.sel);assert(cfg.selected===0);
 const streams=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
 assert(streams.length===1&&A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
 const s=A.read(streams[0]),p=P.sections(s,0,codec);
 assert(!p.error&&p.out[0].kind==='partition');
 const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n])),mem=L.bodies(g);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&mem.length===1&&mem[0].member===1&&mem[0].type==='solid');
 const M=B.build(g),[F,E,V]=maps(g,N),top=topology(g,mem[0],N);
 assert(M.faces.length===q.native.faces&&M.edges.size===q.native.edges&&M.faces.length===6);
 const faces=M.faces.map(f=>{
   const r=F.get(f.id);
   return {face:r.index,stored:f.id,surface:f.surface.type,loops:f.loops.map(l=>l.coedges.map(({edge,sense})=>{
     const e=E.get(edge),a=N.get(e.values.fin),z=N.get(a.values.other),owner=[a,z].find(u=>N.get(u.values.loop)?.values.face===r.index);
     assert(owner);const c=N.get(e.values.curve);
     return {edge:e.index,sense,curve:c?.index??null,curveType:c?.name??null,fin:owner.index};
   }))};
 });
 const controls=g.nodes.filter(n=>n.type===16&&n.values.owner===mem[0].ptr).map(e=>{
  const c=N.get(e.values.curve),b=N.get(c?.values.basis_curve),d=N.get(b?.values.nurbs);
  return {edge:e.index,trim:c?.index??null,base:b?.name,depth:b?.type,dim:d?.values.vertex_dim,degree:d?.values.degree,
    senses:[e.values.sense,c?.values.sense,b?.values.sense],rational:d?.values.rational};
 });
 // TRIM CHECK
 out.push({h,code:q.code,config:cfg.selected,body:mem[0].ptr,stream:hash(s),expanded:hash(x),top,controls,faces,trims});
}
assert(!set.size&&out.length===1);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
