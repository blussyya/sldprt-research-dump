'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),z=require('node:zlib');
const [R,ROOT,MODE,INDEX]=process.argv.slice(2);
const O=require(path.resolve(R,'src/container/ole')),D=require(path.resolve(R,'src/container/modern')),H=require(path.resolve(R,'src/container/history'));
const idx=JSON.parse(fs.readFileSync(INDEX));
const seen=new Set(),want=new Set(MODE==='original'?idx.flatMap(([n,a,b,rr])=>a==='managerObjects.configurationString'&&b==='managerCreationList.creationListClass'?rr.map(r=>r[0]):[]):[]);
const exclude=new Set(MODE==='net'?idx:[]);
const word=Buffer.from('moExtObject_c','ascii');
const ok=/^(?:Contents\/)?(?:CMgr|CMgrHdr2|Config-\d+(?:-ResolvedFeatures)?)$/;
async function run(){
 for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=crypto.createHash('sha256').update(raw).digest('hex');
    if(seen.has(h)||exclude.has(h)||MODE==='original'&&!want.has(h))continue;
    seen.add(h);
    const o=D.isOLE2(raw)?O.read(raw):null, all=o?o.entries.filter(x=>x.type===2):D.readDirectory(raw);
    if(!all)continue;
    function read(e){if(!e)return null;
      assert(ok.test(e.name)||/(?:^|\/)History$/.test(e.name));
      if(o)return Buffer.from(o.stream(e));
      const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
      assert.equal(b.length,e.size);assert.equal(D.crc32(b),e.crc);return b;
    }
    const v=H.saved(all.map(e=>e.name),n=>read(all.find(e=>e.name===n)));
    const c=v.version??v.history.at(-1)?.version;
    if(!(c>=4400))continue;
    const out={h,c,ordinary:[]};
    for(const [i,e] of all.entries()){
      if(!ok.test(e.name))continue;
      const b=read(e),k=e.name.split('/').at(-1);
      if(k==='CMgr'||k==='CMgrHdr2'){out[k]=b.toString('base64');continue;}
      if(!b.includes(word))continue;
      out.ordinary.push([i,Number(k.match(/^Config-(\d+)/)[1]),b.toString('base64')]);
    }
    if(out.CMgr&&out.CMgrHdr2&&out.ordinary.length){
       if(!process.stdout.write(JSON.stringify(out)+'\n'))await new Promise(res=>process.stdout.once('drain',res));
    }
 }
}
run().catch(x=>{process.stderr.write(String(x.stack)+'\n');process.exitCode=1;});

