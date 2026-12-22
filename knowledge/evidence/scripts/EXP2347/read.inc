const ids=['7cfc0b37','fa725a5a'];
const prior=JSON.parse(fs.readFileSync(S+'/EXP2239/proof.json'));
const chosen=new Map();
for(const [h,q] of proof)if(ids.includes(h.slice(0,8))){
  const k=prior.sources.filter(x=>x.h===h);assert(k.length===1&&q.group==='net'&&q.sel.selected===k[0].config);
  chosen.set(h,q);
}
assert(chosen.size===2);
for(const file of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(NET,file)),h=hash(raw),q=chosen.get(h);
 if(!q)continue;
 chosen.delete(h);
 const a=L.archive(raw),cfg=q.sel.selected;
 const names=a.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));
 assert.equal(names.length,1);assert.equal(a.code,q.code);
 const sb=a.read(names[0]),z=require('node:zlib'),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error);const [j,...more]=p.out.filter(x=>x.kind==='partition');assert(j&&!more.length);
 const x=Buffer.from(j.body),g=X.parse(x,true),frame=hash(x);
 const priorFace=prior.sources.find(y=>y.h===h);assert(priorFace.frame===frame&&priorFace.body>0);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 const [b,...others]=L.bodies(g);assert(b?.type==='solid'&&b.member===1&&!others.length);
 assert(q.primaryFaces===q.native.faces&&q.localKeptFaces===0&&q.primaryFaces===b.faces);
 rows.push({h,code:q.code,cfg,stream:hash(sb),frame,body:b.ptr,priorFace:priorFace.face,
            schema:g.header.schema,geometry:h.startsWith('7cfc0b37')?geometry(x,g):null});
}
assert(!chosen.size);
console.log(JSON.stringify(rows));
