const scope=JSON.parse(fs.readFileSync(S+'/EXP2147/proof.json'));
const inv=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json'));
const prior=new Set(Object.values(inv).flat().map(x=>x?.fileSHA256));
const chosen=new Map(scope.filter(x=>x.group==='net'&&!prior.has(x.h)&&x.faces.PLANE&&x.faces.CYLINDER&&x.edges.LINE&&x.edges.CIRCLE&&
    Object.keys(x.faces).every(k=>['PLANE','CYLINDER'].includes(k))&&Object.keys(x.edges).every(k=>['LINE','CIRCLE'].includes(k))).map(x=>[x.h,x]));
assert(chosen.size===6);
for(const file of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(NET,file)),h=hash(raw),pin=chosen.get(h);
 if(!pin)continue;
 chosen.delete(h);
 const q=proof.get(h),a=L.archive(raw),cfg=q.sel.selected;
 assert(cfg===pin.config&&a.code===pin.code&&q.group==='net'&&q.primaryFaces===q.native.faces&&q.localKeptFaces===0&&q.native.errors===0);
 const names=a.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));
 assert.equal(names.length,1);
 const sb=a.read(names[0]),z=require('node:zlib'),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error);const [j,...more]=p.out.filter(x=>x.kind==='partition');assert(j&&!more.length);
 const x=Buffer.from(j.body),g=X.parse(x,true),frame=hash(x);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 assert(hash(sb)===pin.stream&&frame===pin.expanded);
 const [b,...others]=L.bodies(g);
 assert(b?.type==='solid'&&b.member===1&&!others.length&&b.ptr===pin.body&&q.primaryFaces===b.faces);
 rows.push({h,code:q.code,cfg,stream:pin.stream,frame,body:b.ptr,schema:g.header.schema,pinnedFaces:pin.faces,pinnedEdges:pin.edges,geometry:geometry(x,g)});
}
assert(!chosen.size);
console.log(JSON.stringify(rows));
