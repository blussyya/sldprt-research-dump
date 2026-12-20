'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {inflateRawSync}=require('node:zlib'),{createHash}=require('node:crypto');
const [R,ROOT,EX,SC]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history');
const excluded=EX?new Set(JSON.parse(fs.readFileSync(EX))):new Set();
const selected=SC?new Set(JSON.parse(fs.readFileSync(SC)).flatMap(x=>x.rows.map(r=>r[0]))):null;
const d=b=>createHash('sha256').update(b).digest('hex'),seen=new Set();
async function main(){
    for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
        const raw=fs.readFileSync(path.join(ROOT,f)),h=d(raw);
        if(excluded.has(h)||seen.has(h)||selected&&!selected.has(h))continue;
        seen.add(h);
        const o=Z.isOLE2(raw)?O.read(raw):null;
        const all=o?o.entries:Z.readDirectory(raw);
        if(!all)continue;
        const ent=all.filter(e=>!o||e.type===2);
        const indexed=new Map(ent.map((e,i)=>[e.name,[i,e]]));
        function read(e){
            if(o)return Buffer.from(o.stream(e));
            assert(e.size<=64*1024*1024);
            const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
            assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
            return b;
        }
        const v=H.saved(all.map(e=>e.name),n=>{
            assert(/(?:^|\/)History$/.test(n));return read(indexed.get(n)[1]);
        });
        const c=v.version??v.history.at(-1)?.version;
        if(!(c>=4400))continue;
        const kw=ent.find(e=>/(?:^|\/)KeyWords$/i.test(e.name));
        for(const [i,e]of ent.entries()){
            const m=/^((?:Contents\/)?Config-(\d+))-ResolvedFeatures$/i.exec(e.name);
            if(!m)continue;
            const b=read(e);
            const lw=indexed.get(m[1]+'-LWDATA');
            if(!lw||!kw||!b.includes(Buffer.from('fffeff00','hex')))continue;
            const row=[h,i,c,Number(m[2]),lw?.[0]??null,b.toString('base64'),lw?read(lw[1]).toString('base64'):'',kw?read(kw).toString('base64'):''];
            if(!process.stdout.write(JSON.stringify(row)+'\n'))await new Promise(resolve=>process.stdout.once('drain',resolve));
        }
    }
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
