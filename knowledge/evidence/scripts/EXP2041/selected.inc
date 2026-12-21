const req=JSON.parse(fs.readFileSync(MAN)), out=[];
for(const q0 of req.rows){
 const q=q0.membership,h=q.h,raw=fs.readFileSync(path.join(FIX,h+'.sldprt'));
 assert(hash(raw)===h&&q.group==='net'&&q.sel.selected===0);
 const A=L.archive(raw),cfgBlob=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 const meta=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
 input:JSON.stringify({[h]:{code:A.code,cmgr:cfgBlob('CMgr'),header:cfgBlob('CMgrHdr2')}})}))[h];
 const cfg=L.select(A,meta);assert.deepEqual(cfg,q.sel);
 const names=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
 assert(names.length===1&&A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
 const st=A.read(names[0]),p=P.sections(st,0,codec);
 assert(!p.error&&p.out[0].kind==='partition');
 const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n])), mem=L.bodies(g);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&mem.length===1&&mem[0].member===1&&mem[0].type==='solid');
 const M=B.build(g),[F,E,V]=maps(g,N),top=topology(g,mem[0],N);
 assert(M.faces.length===q.native.faces&&M.edges.size===q.native.edges);
 const faces=M.faces.map(f=>{
  const r=F.get(f.id);
  return {face:r.index,stored:f.id,surface:f.surface.type,loops:f.loops.map(l=>l.coedges.map(({edge,sense})=>{
    const e=E.get(edge),a=N.get(e.values.fin),z=N.get(a.values.other),owner=[a,z].find(u=>N.get(u.values.loop)?.values.face===r.index);
    assert(owner);
    const c=N.get(e.values.curve);
    return {edge:e.index,sense,curve:c.index,curveType:c.name,fin:owner.index};
  }))};
 });
 const detailed=whole(x,g,N,mem[0],M,F,E,V,faces,top);
 assert(detailed.faceRoster.some(f=>f.savedFace===q0.preflight.meridian.face&&f.split?.noSharedPlane));
 out.push({h,code:q.code,config:cfg,body:mem[0].ptr,stream:hash(st),expanded:hash(x),top,olderMeridian:q0.preflight.meridian,...detailed});
}
console.log(JSON.stringify({preflightSourceCount:req.preflightSourceCount,completePreflightCount:req.completePreflightCount,rows:out}));
