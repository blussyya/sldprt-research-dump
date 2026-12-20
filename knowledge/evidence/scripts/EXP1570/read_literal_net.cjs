'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {inflateRawSync}=require('node:zlib'),{createHash}=require('node:crypto');
const [R,ROOT,EX]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history'),excluded=new Set(JSON.parse(fs.readFileSync(EX)));
const d=b=>createHash('sha256').update(b).digest('hex');
const seen=new Set();
async function main(){
    for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(f))continue;
        const raw=fs.readFileSync(path.join(ROOT,f)),h=d(raw);
        if(excluded.has(h)||seen.has(h))continue;
        seen.add(h);
        const o=Z.isOLE2(raw)?O.read(raw):null;
        const all=o?o.entries:Z.readDirectory(raw);
        if(!all)continue;
        const ent=all.filter(e=>!o||e.type===2);
        function read(e){
            if(o)return Buffer.from(o.stream(e));
            assert(e.size<=64*1024*1024);
            const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
            assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
            return b;
        }
        const v=H.saved(all.map(e=>e.name),n=>{
            assert(/(?:^|\/)History$/.test(n));return read(ent.find(e=>e.name===n));
        });
        const c=v.version??v.history.at(-1)?.version;
        if(!(c>=4400))continue;
        const hist=[...new Set([c,...v.history.map(o=>o.version)].filter(Number.isInteger))];
        const needle=Buffer.alloc(10);needle.writeUInt32LE(c,0);needle.writeUInt16LE(1,8);
        for(const [i,e]of ent.entries()){
            if(!/(?:^|\/)Config-[0-9]+-ResolvedFeatures$/.test(e.name))continue;
            const b=read(e);
            if(!b.includes(needle))continue;
            const line=JSON.stringify([h,i,c,b.toString('base64'),hist])+'\n';
            if(!process.stdout.write(line))await new Promise(resolve=>process.stdout.once('drain',resolve));
        }
    }
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
