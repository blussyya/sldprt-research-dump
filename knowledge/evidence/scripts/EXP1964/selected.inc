const target=process.env.CHECK_TARGET;
assert(['317b22319db019436e89c12732dc5b0c8c9ca31ea64c434a6c248e47cfaa0ab0','81c8502ac74678b43b8646f02bea93385a8f425030c41bbf6f93f61c463a4645'].includes(target));
const inventory=JSON.parse(fs.readFileSync(S+'/EXP1962/inventory.json'));
assert(![...inventory.solids,...inventory.sheets].some(r=>r.fileSHA256===target));
const batch=JSON.parse(fs.readFileSync(MAN)).rows;
const q=batch.find(r=>r.h===target);
assert(q.group==='net'&&q.code===(target.startsWith("317b2231")?10000:9000)&&q.sel.selected===0&&q.sel.ids.length===1&&q.sel.ids[0]===0&&q.sel.selected===0);
let result=null;
for(const fn of fs.readdirSync(FIX,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(fn))continue;
 const raw=fs.readFileSync(path.join(FIX,fn));if(hash(raw)!==target)continue;
 assert(result===null);
 const A=L.archive(raw);
 function cfgBlob(k){const n=A.exact(k);return n?A.read(n).toString('base64'):null;}
 const {execFileSync}=require('node:child_process');
 const metadata=JSON.parse(execFileSync('python3',['-B',path.join(S,'EXP1284/check_cmgr_rows.py'),S],{
   input:JSON.stringify({[target]:{code:A.code,cmgr:cfgBlob('CMgr'),header:cfgBlob('CMgrHdr2')}})
 }))[target];
 const cfg=L.select(A,metadata);
 assert.deepEqual(cfg,q.sel);
 assert(A.code===q.code&&cfg.selected===0&&cfg.stampCompared&&cfg.ids.length===1);
 const names=A.names.filter(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
 const loc=A.names.filter(n=>/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n));
 assert.equal(loc.length,0);assert.equal(names.length,1);
 const x=A.read(names[0]),p=P.sections(x,0,codec);
 assert(!p.error&&p.out[0].kind==='partition');
 const b0=Buffer.from(p.out[0].body),g=X.parse(b0,true),N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 const b=L.bodies(g);
 assert(b.length===1&&b[0].type==='solid'&&!b[0].ambiguousMember&&b[0].member===1);
 const M=B.build(g),[F,E,V]=maps(g,N),audit=auditRaw(b0,g,N,b[0]),top=topology(g,b[0],N);
 assert(M.faces.length===q.native.faces);
 const faces=M.faces.map(face=>{
   const f=F.get(face.id);
   return {face:f.index,stored:face.id,surface:face.surface.type,sense:[f.values.sense,N.get(f.values.surface).values.sense],
    loops:face.loops.map(l=>l.coedges.map(({edge,sense})=>{
      const e=E.get(edge),cv=N.get(e.values.curve),a=N.get(e.values.fin),b=N.get(a.values.other);
      const owner=[a,b].find(z=>N.get(z.values.loop)?.values.face===f.index);
      assert(owner);
      return {edge:e.index,sense,curve:cv.index,curveType:cv.name,vertices:[a.values.vertex,b.values.vertex],fin:owner.index};
    }))};
 });
 const analyticDomain=whole(b0,g,N,b[0],M,F,E,V,faces,top);
 result={h:target,config:0,code:A.code,cfg,body:b[0].ptr,nativeMember:b[0].member,stream:hash(x),expanded:hash(b0),audit,top,faces,analyticDomain};
}
assert(result);
console.log(JSON.stringify(result));
