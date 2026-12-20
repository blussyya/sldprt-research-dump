'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {inflateRawSync}=require('node:zlib'),{createHash}=require('node:crypto');
const [rr,root,ex,mode,frames]=process.argv.slice(2);
const [R,ROOT,EX]=[rr,root,ex].map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history'),excluded=new Set(JSON.parse(fs.readFileSync(EX)));
const scope=Map.groupBy(JSON.parse(fs.readFileSync(frames)).rows,r=>r.h);
const d=b=>createHash('sha256').update(b).digest('hex');
const seen=new Set();
async function main(){
    for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(f))continue;
        const raw=fs.readFileSync(path.join(ROOT,f)),h=d(raw);
        if(!scope.has(h)||excluded.has(h)||seen.has(h)||(mode==='net'&&parseInt(h.slice(0,2),16)>=32))continue;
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
        const kw=ent.filter(e=>/^(?:swXmlContents\/)?KeyWords(?:__ZLB)?$/i.test(e.name));
        if(kw.length!==1)continue;
        const index=read(kw[0]).toString('base64'), packed=/__ZLB$/i.test(kw[0].name);
        for(const [i,e]of ent.entries()){
            if(!/(?:^|\/)Config-[0-9]+-ResolvedFeatures$/.test(e.name)||!scope.get(h).some(q=>q.i===i))continue;
            const b=read(e);
            const line=JSON.stringify([h,i,c,b.toString('base64'),index,packed])+'\n';
            if(!process.stdout.write(line))await new Promise(resolve=>process.stdout.once('drain',resolve));
        }
    }
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
