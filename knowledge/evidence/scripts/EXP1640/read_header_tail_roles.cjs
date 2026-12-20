'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,PROOF,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=require(R+'/src/container/history');
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.map(x=>[x.h,x]));
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),q=W.get(h);
    if(!q)continue;
    W.delete(h);
    const A=L.archive(raw);
    assert.equal(q.code,A.code);
    const history=H.saved(A.names,n=>A.read(n)).history;
    const out={h,group:q.group,code:q.code,sel:q.sel,
        history:history.map(x=>x.time?Date.parse(x.time)/1000:null),
        measures:q.native?[q.native.bodies,q.native.faces,q.native.edges,q.native.vertices]:null};
    if(A.exact('Header2'))out.head=A.read(A.exact('Header2')).toString('base64');
    const m=A.exact('ModelStamps');
    if(m&&A.read(m).length===12)out.stamps=[0,4,8].map(i=>A.read(m).readUInt32LE(i));
    out.models=A.names.flatMap(n=>{
        const m=n.match(/^(?:Contents\/)?Config-(\d+)-ModelHeader$/i);
        return m?[[Number(m[1]),A.read(n).toString('base64')]]:[];
    });
    console.log(JSON.stringify(out));
}
assert.equal(W.size,0);

