'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(s=>path.resolve(s));
const O=require(R+'/src/container/ole'), H=require(R+'/src/container/history');
const {Reader}=require(S+'/EXP079/archive');
const HASH=x=>createHash('sha256').update(x).digest('hex');
const declare=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
const wanted=new Map([['3a1007ea',[1500,'Config-0',9]],['77b81e1c',[1950,'Config-0',19]],
    ['ab35db15',[629,'Definition',14]]]);
const docs=[];
const spans=[];
const shifted=[-4,-2,2,4];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=HASH(raw),key=h.slice(0,8);
    if(!wanted.has(key))continue;
    const [code,leaf,count]=wanted.get(key);wanted.delete(key);
    const A=O.read(raw),all=A.entries.filter(o=>o.type===2);
    const get=n=>all.find(e=>e.name.split('/').at(-1)===n);
    const safe=n=>/^(?:Contents\/)?(?:Definition|Config-0|(?:_MO_VERSION_\d+\/)?History)$/.test(n);
    const src=e=>{assert(safe(e.name)||/^_MO_VERSION_\d+\/History$/.test(e.name));return Buffer.from(A.stream(e));};
    const e=get(leaf),b=src(e);
    const v=H.saved(all.map(x=>x.name),n=>src(all.find(e=>e.name===n)));
    assert.equal(v.version??v.history.at(-1)?.version,code);
    const logs=declare('moLogs_c'),stamp=declare('moStamp_c'),list=declare('suObList');
    const marker=b.indexOf(list);
    const r=new Reader(b,1);
    r.p=marker;assert(marker>=0&&marker<180);
    assert.deepEqual(r.bytes(list.length),list);
    assert.equal(r.u16(),count);
    function ref(l,t,i){
        if(i===0)assert.deepEqual(r.bytes(l.length),l);
        else assert.equal(r.u16(),t);
    }
    const info=[],names=[];
    let nst=0;
    for(let j=0;j<count;j++){
        const p=r.p;ref(logs,0x800a,j);
        const m=r.u16();assert(m>0&&m<64);
        const data=[];
        for(let i=0;i<m;i++){
            const s=r.p;ref(stamp,0x800c,nst++);
            const k=r.u32(),f=r.u16(),time=r.u32(),event=r.str();
            assert(event.length>0);if(code===1500)assert(k===0||k===1);
            assert(time>500000000&&time<2200000000);
            if(code===1500)assert.equal(event,k===0?'Created':'Modified');
            data.push([s,r.p,k]);
        }
        const word=r.u32();if(code===1500)assert.equal(word,j);
        const name=r.str();assert(name.length);
        names.push(name);info.push([p,r.p,j,word,data]);
    }
    const originSlot=names.indexOf('Origin');assert(originSlot>0&&names.lastIndexOf('Origin')===originSlot);
    const a=b.indexOf(declare('moOriginProfileFeature_c')),s=b.indexOf(declare('sgSketch'),a);
    assert(a>r.p&&s>a&&s-a<164);
    const between=b.subarray(a,s);
    assert(between.includes(Buffer.from('Origin'))||between.includes(Buffer.from('Origin','utf16le')));
    const other=b.indexOf(declare('moProfileFeature_c'),s);
    assert((other<0)===(code===1500));
    const p=s+declare('sgSketch').length, q=p+4;
    assert.equal(b.readUInt16LE(p),1);
    assert.equal(b.readUInt16LE(p+2),0);
    const trial=i=>i+32<=b.length&&b.readUInt16LE(i)===31&&b.readDoubleLE(i+2)===0&&b.readDoubleLE(i+10)===0
       &&b.readUInt16LE(i+18)===1&&b.subarray(i+20,i+28).equals(Buffer.alloc(8))&&b.readInt32LE(i+28)===-2;
    const choices=[];for(let off=q+37;off<q+67;off++)if(trial(off))choices.push(off);
    const p0=choices[0]??null;
    assert.equal(choices.length,code===629?0:1);
    if(p0!==null)assert(!shifted.some(d=>trial(p0+d)));
    const def=code===1500?src(get('Definition')):null;
    docs.push({h,code,stream:all.indexOf(e),streamSha:HASH(b),logs:[marker,r.p],items:info,originSlot,
        defaultOnly:(code===1500&&names.every(n=>/^(?:Part\d+|Annotations|Plane[123]|Origin|Lighting|Ambient|Directional1)$/.test(n))),
        originAt:a,sketchAt:s,firstPointCount:p,pointAt:p0,
        pointWordOffset:p0===null?null:p0-q,pointFormAndZeroXY:p0!==null,
        shiftedAccepted:p0===null?null:shifted.filter(d=>trial(p0+d)),
        literalUserProfileAfterOrigin:other<0?null:other,
        definitionHasOriginDeclaration:def===null?null:def.includes(declare('moOriginProfileFeature_c')),
        recognizedBodyStreamNames:all.filter(z=>/^(?:Contents\/)?(?:Default|Config-\d+-Body|Partition|Config-\d+-Partition)$/.test(z.name)).length});
    if(code===1500){
        for(const [x,y,k]of [[s,p,'classDeclaration'],[p,p+2,'pointCount'],[p0,p0+2,'pointForm'],
            [p0+2,p0+18,'localPointXYMetres'],[p0+20,p0+22,'pointUseCount'],[p0+26,p0+28,'pointCentreUseCount'],
            [p0+28,p0+32,'pointMinusTwo']])
            spans.push([h,all.indexOf(e),x,y,'earlyOriginSketch.'+k]);
    }
}
assert(!wanted.size);
assert.equal(spans.reduce((s,r)=>s+r[3]-r[2],0),42);
console.log(JSON.stringify({docs:docs.sort((a,b)=>a.code-b.code),proposed:spans}));
