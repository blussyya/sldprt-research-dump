const {membership:q,first,prior,naming}=JSON.parse(fs.readFileSync(MAN));let result=null;
for(const name of fs.readdirSync(FIX,{recursive:true})){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,name)),h=hash(raw);if(h!==q.h)continue;
 assert(!result);
 const A=L.archive(raw),src=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 const cfg=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})
 }))[h]);
 assert.deepEqual(cfg,q.sel);assert(cfg.selected===6&&q.code===A.code&&A.code===3400);
 const names=A.names.filter(n=>/^(?:Contents\/)?Config-6-Partition$/i.test(n));
 assert(names.length===1&&A.names.every(n=>!/^(?:Contents\/)?Config-6-FeatureBodies\/LocalBodies$/i.test(n)));
 const stream=A.read(names[0]),P0=P.sections(stream,0,codec);
 assert(!P0.error&&P0.out[0].kind==='partition'&&hash(stream)===first.streamDigest);
 const x=Buffer.from(P0.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&hash(x)===first.expandedDigest);
 const M=B.build(g),mem=L.bodies(g),[F,E,V]=maps(g,N),top=topology(g,mem[0],N);
 assert(mem.length===1&&mem[0].member===1&&mem[0].type==='solid'&&M.faces.length===13&&M.edges.size===12&&M.vertices.size===0);
 const faces=M.faces.map(f=>{
  const r=F.get(f.id);
  return {face:r.index,stored:f.id,surface:f.surface.type,loops:f.loops.map(l=>l.coedges.map(({edge,sense})=>{
   const e=E.get(edge),a=N.get(e.values.fin),b=N.get(a.values.other),owner=[a,b].find(u=>N.get(u.values.loop)?.values.face===r.index);
   assert(owner);const c=N.get(e.values.curve);return {edge:e.index,sense,curve:c.index,curveType:c.name,fin:owner.index};
  }))};
 });
 const nf=new Map();
 for(const f0 of naming)for(const i of f0.face){assert(!nf.has(i));nf.set(i,[f0.class,f0.id]);}
 assert(nf.size===faces.length&&faces.every(f=>nf.has(f.face)));
 assert.deepEqual(faces.filter(f=>f.surface==='cone').map(f=>f.face).sort((a,b)=>a-b),naming[1].face.slice().sort((a,b)=>a-b));
 result={naming,h,code:A.code,config:cfg,body:mem[0].ptr,stream:hash(stream),expanded:hash(x),top,
         earlierFaceGate:{pass:prior.pass,fail:prior.fail},...whole(x,g,N,mem[0],M,F,E,V,faces,top)};
}
assert(result);
console.log(JSON.stringify(result));
