const WW=new Map();
const Q0=JSON.parse(fs.readFileSync(PROOF)).rows;
const known=JSON.parse(fs.readFileSync(process.env.PINS));
for(const q of Q0)if(['ef3339c8','f456740d'].includes(q.h.slice(0,8))){
 WW.set(q.h,{h:q.h,config:q.sel.selected,code:q.code});
}
const chosen=WW;
for(const file of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(NET,file)),h=hash(raw),pin=chosen.get(h);
 if(!pin)continue;
 chosen.delete(h);
 const q=proof.get(h),a=L.archive(raw),cfg=q.sel.selected;
 assert(cfg===pin.config&&a.code===pin.code&&q.group==='net'&&q.primaryFaces===q.native.faces&&q.localKeptFaces===0&&q.native.errors===0);
 const names=a.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));
 assert.equal(names.length,1);
 assert(q.native.errors===0&&q.native.bodies===1&&q.native.faces===q.primaryFaces&&q.localKeptFaces===0);
 const src=k=>{const m=a.exact(k);return m?a.read(m).toString('base64'):null;};
 const meta=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify({[h]:{code:a.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
 assert.deepEqual(L.select(a,meta),q.sel);
 const sb=a.read(names[0]),z=require('node:zlib'),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error);const [j,...more]=p.out.filter(x=>x.kind==='partition');assert(j&&!more.length);
 const x=Buffer.from(j.body),g=X.parse(x,true),frame=hash(x);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);

 const pin0=known.find(v=>v.h===h);assert(pin0?.status==='complete'&&pin0.digest===frame&&pin0.streamDigest===hash(sb)&&pin0.config===cfg);
 const [b,...others]=L.bodies(g);
 assert(b?.type==='solid'&&b.member===1&&!others.length&&q.primaryFaces===b.faces);
 rows.push({h,code:q.code,cfg,stream:hash(sb),frame,body:b.ptr,schema:g.header.schema,geometry:geometry(x,g)});
}
assert(!chosen.size);
console.log(JSON.stringify(rows));
