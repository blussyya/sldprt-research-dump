'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,SKIP]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const sha=b=>createHash('sha256').update(b).digest('hex');
const skip=new Set(JSON.parse(fs.readFileSync(SKIP)));
const low=Buffer.from([255,255,1,0,10,0,...Buffer.from('moRelMgr_c')]);
const high=Buffer.from([255,255,1,0,13,0,...Buffer.from('moEnvFolder_c')]);
async function main(){
 for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const file=fs.readFileSync(path.join(ROOT,f)),h=sha(file);
    if(skip.has(h))continue;
    skip.add(h);
    const o=Z.isOLE2(file)?O.read(file):null,all=o?o.entries:Z.readDirectory(file);
    const ent=all.filter(e=>!o||e.type===2);
    function read(e){
      if(o)return Buffer.from(o.stream(e));
      assert(e.size<=64*1024*1024);
      const b=inflateRawSync(file.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
      assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
    }
    const history=H.saved(ent.map(e=>e.name),p=>{assert(/^(?:Contents\/)?History$/i.test(p));return read(ent.find(e=>e.name===p));});
    const code=history.version??history.history.at(-1)?.version;
    if(code<4400||!code)continue;
    for(const [i,e] of ent.entries()){
      if(!/^(?:Contents\/)?Config-\d+$/i.test(e.name))continue;
      const b=read(e),a=b.indexOf(low),z=b.lastIndexOf(high)+high.length;
      if(a<0||z<=a||!b.subarray(z-high.length,z).equals(high))continue;
      const line=JSON.stringify([h,o?all.indexOf(e):i,code,a,b.subarray(a,z).toString('base64')])+'\n';
      if(!process.stdout.write(line))await new Promise(ok=>process.stdout.once('drain',ok));
    }
 }
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
