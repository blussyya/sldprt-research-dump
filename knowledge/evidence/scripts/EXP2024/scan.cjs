'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,F,LIST]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');
const sha=b=>createHash('sha256').update(b).digest('hex');
const pin=new Set(JSON.parse(fs.readFileSync(LIST)));
const name=Buffer.from('faceRadiusObject_c'),decl=Buffer.concat([Buffer.from([255,255,1,0,name.length,0]),name]);
const tail=Buffer.from('ffff000003ffffffff00000000000080bf','hex');
const RF=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i;
const roster=[], r={parts:0,missingHistory:0,rfStreams:0,fences:0,decls:0,displacedFences:0};
for(const file of fs.readdirSync(F,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(p=>p==='not-a-part'||p==='.git'))continue;
    const raw=fs.readFileSync(path.join(F,file)), h=sha(raw);
    if(!pin.delete(h))continue;
    ++r.parts;
    const ole=Z.isOLE2(raw)?O.read(raw):null;
    const dir=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    if(!dir)continue;
    function read(e){
        assert(e&&(RF.test(e.name)||/(?:^|\/)History$/.test(e.name)));
        if(ole)return Buffer.from(ole.stream(e));
        const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
    }
    const v=H.saved(dir.map(x=>x.name),n=>read(dir.find(x=>x.name===n)));
    const hist=new Set(v.history.map(x=>x.version)),save=v.version??v.history.at(-1)?.version??null;
    if(!hist.size)++r.missingHistory;
    for(let i=0;i<dir.length;++i){
        const m=RF.exec(dir[i].name);
        if(!m)continue;
        ++r.rfStreams;
        const b=read(dir[i]), cfg=+m[1];
        for(let a=b.indexOf(decl);a>=0;a=b.indexOf(decl,a+1)){
            ++r.decls;
            const test=d=>a+77+d<=b.length&&b.subarray(a+42+d,a+42+d+tail.length).equals(tail)&&hist.has(b.readUInt32LE(a+73+d));
            if(test(0))++r.fences;
            r.displacedFences+=[-4,-2,2,4].map(test).filter(Boolean).length;
            const frames=[];
            for(const d of [-96,-68]){
                const p=a+d;
                if(p<0)continue;
                const k=[0,2,4,6].map(o=>b.readUInt16LE(p+o));
                if(k[0]<0x8000||k[0]>=0xffff||k[1]||k[2]<0x8000||k[2]>=0xffff||!k[3]||k[3]>=0x8000)continue;
                frames.push(p);
            }
            roster.push([h,save,cfg,i,a,sha(b),test(0),frames]);
        }
    }
}
assert.equal(pin.size,0);roster.sort((a,b)=>a[0].localeCompare(b[0])||a[3]-b[3]||a[4]-b[4]);
console.log(JSON.stringify({counts:r,rows:roster}));
