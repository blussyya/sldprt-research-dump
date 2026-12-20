'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto'), {inflateRawSync}=require('node:zlib');
const [R,ROOT,PROOF,EXCLUDE]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'), Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history');
const hash=b=>createHash('sha256').update(b).digest('hex');
const mode=EXCLUDE?'net':'original';
const source=mode==='original'?JSON.parse(fs.readFileSync(PROOF)):{streams:[]};
const skip=new Set(EXCLUDE?JSON.parse(fs.readFileSync(EXCLUDE)):[]);
const want=new Map(), rows=[], rejects=[], streams=[], visited=new Set(), stats={shifted:0}, codes={};
const inc=k=>stats[k]=(stats[k]??0)+1;
for(const r of source.streams){
    const [h]=r;
    if(!want.has(h))want.set(h,[]);
    want.get(h).push(r);
}
const frame=Buffer.alloc(16);
frame.writeDoubleLE(1e100,0);frame.writeDoubleLE(1e100,8);
function right(d,z){
    if(z<22||z+40>d.length||!d.subarray(z+22,z+38).equals(frame))return false;
    const t=d.readUInt16LE(z),a=d.readUInt32LE(z+2),b=d.readUInt32LE(z+6),c=d.readUInt32LE(z+10);
    return t>=0x8000&&t<65535&&((a===1&&b===0)||(a===0xffffffff&&b===0xffffffff))&&
           c>0&&c<=4096&&d.readUInt16LE(z+38)===0;
}
function marker(b,z,j=0){
    z+=j;
    if(z<22||z>b.length)return 0;
    if(b.subarray(z-22,z-12).some(x=>x)||b.subarray(z-8,z).some(x=>x))return 0;
    return b.readUInt32LE(z-12);
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=hash(raw);
    if(visited.has(h)||skip.has(h)||mode==='original'&&!want.has(h))continue;
    visited.add(h);
    const ole=Z.isOLE2(raw)?O.read(raw):null;
    const all=ole?ole.entries:Z.readDirectory(raw);
    if(!all){inc('noDirectory');continue;}
    const get=e=>{
        if(!e)return null;
        if(ole)return Buffer.from(ole.stream(e));
        if(e.size>64*1024*1024)throw Error('stream exceeds check limit');
        const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
        assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
        return b;
    };
    const ends=e=>e.name.split('/').at(-1);
    const entries=all.filter(e=>!ole||e.type===2);
    const hh=entries.filter(e=>ends(e)==='History');
    if(hh.length!==1){inc('noHistory');continue;}
    const [e0]=hh;
    const parsed=H.saved(all.map(e=>e.name),n=>{
        assert.equal(n,e0.name);
        return get(e0);
    });
    if(!parsed.version||parsed.error){inc('badHistory');continue;}
    const c=parsed.version, history=new Set(parsed.history.map(x=>x.version).filter(x=>x>0&&x<=c));
    inc('historyFiles');
    const b0=get(e0), dh=hash(b0);
    const rf=entries.filter(e=>/^Config-[0-9]+-ResolvedFeatures$/.test(ends(e))).map(e=>[e,get(e)]);
    if(mode==='original'){
        const w=want.get(h);
        const rn=new Map();
        for(const [,i,k,n,s]of w){
            const candidates=k==='History'?[[e0,b0]]:rf;
            assert(k==='History'||k==='Config-N-ResolvedFeatures');
            const matches=candidates.filter(([,b])=>b.length===n&&hash(b)===s);
            assert(matches.length>0);
            rn.set(i,matches[0][1]);streams.push([h,i,k,n,s]);
        }
        for(const [f,i,p,c1,v,l,n]of source.rows){
            if(f!==h)continue;
            const d=rn.get(i),z=p+12;
            assert.equal(c,c1);assert(right(d,z));assert.equal(marker(d,z),v);assert(history.has(v));
            assert([-4,-2,2,4].every(j=>!history.has(marker(d,z,j))));
            rows.push([f,i,p,c1,v,l,n]);
        }
        for(const [f,i,p,c1,v,hh]of source.rejected){
            if(f!==h)continue;
            const d=rn.get(i),z=p+12;
            assert.equal(c,c1);assert(right(d,z));assert.equal(marker(d,z),v);assert(!history.has(v));
            assert.deepEqual([...history].sort((a,b)=>a-b),hh);
            rejects.push([f,i,p,c1,v,hh]);
        }
        want.delete(h);continue;
    }
    let affected=false;
    for(const [e,b]of rf){
        let q=-1,flag=false;
        while((q=b.indexOf(frame,q+1))>=0){
            const z=q-22;
            if(!right(b,z))continue;
            inc('boundedReferences');
            const t=marker(b,z);
            if(!t)continue;
            affected=true;flag=true;inc('nonzeroMarker');
            if(!history.has(t)){
                inc('historyRefused');rejects.push([h,ends(e),z-12,c,t,[...history].sort((a,b)=>a-b)]);continue;
            }
            inc('matched');if(t<c)inc('earlier');
            if(t===c)inc('sameCurrent');
            codes[c]=(codes[c]??0)+1;
            stats.shifted+= [-4,-2,2,4].filter(j=>history.has(marker(b,z,j))).length;
            rows.push([h,ends(e),z-12,c,t]);
        }
        if(flag)streams.push([h,ends(e),b.length,hash(b)]);
    }
    if(affected)streams.push([h,'History',b0.length,dh]);
}
if(mode==='original'){
    assert.equal(want.size,0);
    assert.equal(rows.length,source.rows.length);
    assert.equal(rejects.length,source.rejected.length);
}
const sort=(a,b)=>a[0].localeCompare(b[0])||String(a[1]).localeCompare(String(b[1]))||(a[2]-b[2]);
process.stdout.write(JSON.stringify({mode,stats,matchedBySaveCode:codes,rows:rows.sort(sort),rejected:rejects.sort(sort),streams:streams.sort(sort)})+'\n');
