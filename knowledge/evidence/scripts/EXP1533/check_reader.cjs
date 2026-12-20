'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const readline=require('node:readline');
const [reader,original,net]=process.argv.slice(2);
const H=require(path.resolve(reader,'src/container/history'));
const files=new Map();
for(const [group,loc] of [['original',original],['net',net]]){
    for(const r of JSON.parse(fs.readFileSync(loc)).rows)if(r.folder)files.set(r.h,{group,r});
}
function rawDateLists(b){
    let p=0;
    function u8(){return b.readUInt8(p++);}
    function u16(){const x=b.readUInt16LE(p);p+=2;return x;}
    function u32(){const x=b.readUInt32LE(p);p+=4;return x;}
    function declaration(name){
        const a=u16();
        if(a!==0xffff){assert(a>=0x8000);return;}
        assert.equal(u16(),1);
        const length=u16(), found=b.toString('ascii',p,p+length);p+=length;
        assert.equal(found,name);
    }
    declaration('moVersionHistory_c');
    const count=u32(), entries=[];
    assert(count>0&&count<1000);
    for(let j=0;j<count;j++){
        u32();u16();u32();
        const count=u8();
        if(count===255){assert.equal(u16(),0xfffe);const n=u8();p+=2*n;}
        else p+=count;
        const release=u32();
        declaration('moDateCodeHistory_c');
        const n=u32();assert(n<100);
        entries.push({release,dates:Array.from({length:n},()=>u32()&0xffffff)});
    }
    return entries;
}
const cases=[];
(async()=>{
 for await(const l of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
    const [h,code,streams]=JSON.parse(l);
    if(!files.has(h))continue;
    const {group,r}=files.get(h);
    files.delete(h);
    const B=Buffer.from(streams.find(([i,n])=>i===r.s&&/^SWIFT\//i.test(n))[2],'base64');
    assert.equal(createHash('sha256').update(B).digest('hex'),r.digest);
    const raw=Buffer.from(streams.find(([,n])=>/(?:^|\/)History$/.test(n))[2],'base64');
    const parsed=H.parseHistory(raw), saved=rawDateLists(raw);
    assert.equal(parsed.length,saved.length);
    for(const [i,p] of parsed.entries()){
        assert.equal(p.version,saved[i].release);
        assert.equal(p.date?p.date.year*1000+p.date.day:0,saved[i].dates.at(-1)??0);
    }
    const at=r.folder.at(-1)+57, release=B.readUInt32LE(at), date=B.readUIntLE(at+12,3);
    const rows=parsed.flatMap((x,j)=>x.version===release?[j]:[]);
    assert(rows.length);
    const dates=rows.filter(j=>saved[j].dates.includes(date));
    const finalDates=rows.filter(j=>saved[j].dates.at(-1)===date);
    cases.push({h,group,stream:r.s,code,releaseAt:at,release,matchingReleaseRows:rows,matchingBuildDateRows:dates,matchingFinalBuildDateRows:finalDates});
 }
 assert.equal(files.size,0);
 assert.equal(cases.length,21);
 assert.deepEqual(cases.filter(x=>!x.matchingBuildDateRows.length).map(x=>x.h.slice(0,8)),['0300df37']);
 assert.deepEqual(cases.filter(x=>x.matchingBuildDateRows.length&&!x.matchingFinalBuildDateRows.length).map(x=>x.h.slice(0,8)).sort(),['23c52551','4361a0f3']);
 console.log(JSON.stringify(cases.sort((a,b)=>a.h.localeCompare(b.h))));
})().catch(e=>{console.error(e);process.exitCode=1;});
