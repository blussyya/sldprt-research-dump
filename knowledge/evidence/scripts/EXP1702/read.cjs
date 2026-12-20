'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,PROOF,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=require(R+'/src/container/history');
const rows=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.map(({h,group,code})=>[h,[group,code]]));
const safe=/^(?:Contents\/)?(?:History|CMgrHdr2|CMgr|Header2|ModelStamps|Config-\d+-ModelHeader)$/i;
const b64=b=>b?.toString('base64')??null;
const exact=(n,r)=>new RegExp('^(?:Contents/)?'+r+'$','i').test(n);
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f));
    const h=createHash('sha256').update(raw).digest('hex'),q=rows.get(h);
    if(!q)continue;
    rows.delete(h);
    const a=L.archive(raw);
    assert.equal(q[1],a.code);
    function get(label){
        const n=a.names.filter(n=>exact(n,label));
        if(n.length!==1)return null;
        assert(safe.test(n[0]));
        return a.read(n[0]);
    }
    const models=a.names.flatMap(n=>{
        const m=n.match(/^(?:Contents\/)?Config-(\d+)-ModelHeader$/i);
        if(!m)return [];
        assert(safe.test(n));
        return [[+m[1],b64(a.read(n))]];
    });
    const nativeIds=[...new Set(a.names.flatMap(n=>{
        if(exact(n,'Partition'))return [0];
        const m=n.match(/^(?:Contents\/)?Config-(\d+)-(?:Partition|FeatureBodies\/LocalBodies)$/i);
        return m?[+m[1]]:[];
    }))].sort((x,y)=>x-y);
    let historyTimes=[];
    try {const b=get('History');if(b)historyTimes=H.parseHistory(b).map(r=>r.time===null?null:Date.parse(r.time)/1000);} catch {}
    console.log(JSON.stringify({h,g:q[0],c:a.code,models,nativeIds,historyTimes,
               ...Object.fromEntries(['CMgrHdr2','CMgr','Header2','ModelStamps'].map(k=>[k,b64(get(k))]))}));
}
assert.equal(rows.size,0);
