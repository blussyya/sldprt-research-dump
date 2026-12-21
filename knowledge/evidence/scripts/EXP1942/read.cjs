'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,S,N,RO,Q]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),h=b=>createHash('sha256').update(b).digest('hex');
const P=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const jobs=[], input={};
for(const r of JSON.parse(fs.readFileSync(RO)).rows){
    if(r.group!=='net'||r.sel?.selected==null)continue;
    const f=path.join(N,r.h+'.sldprt'),b=fs.readFileSync(f);assert.equal(h(b),r.h);
    const A=L.archive(b),cfg=r.sel.selected;
    assert(A&&A.code===r.code);
    const names=A.names.filter(n=>new RegExp('^(?:Contents/)?'+(cfg===0?'(?:Config-0-)?':'Config-'+cfg+'-')+'Partition$','i').test(n));
    if(names.length!==1||A.names.some(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n)))continue;
    const v=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
    input[r.h]={code:r.code,cmgr:v('CMgr'),header:v('CMgrHdr2')};
    jobs.push([r,f,names[0]]);
}
function run(f,q){
    const p=spawnSync('python3',['-B',f,S],{input:JSON.stringify(q),maxBuffer:128*1024*1024});
    assert.equal(p.status,0,p.stderr.toString());
    return JSON.parse(p.stdout);
}
const old=run(S+'/EXP1284/check_cmgr_rows.py',input);
const strict=run(Q,input);
function gate(row,s){
    return s.selected===row.sel.selected&&['flag','flag-and-header','header'].includes(s.why)&&
        (s.matching.length===1&&s.matching[0]===s.selected||s.managerRosterAgrees&&s.active.length===1&&s.stamps.length===1&&s.stamps[0]===s.selected);
}
const outs=[];
for(const [r,f,stream] of jobs){
   const A=L.archive(fs.readFileSync(f)),before=L.select(A,old[r.h]),after=L.select(A,strict[r.h]);
   if(gate(r,before)===gate(r,after)&&gate(r,before))continue;
   const src=input[r.h],hashes=Object.fromEntries(['cmgr','header'].map(k=>[k,src[k]&&h(Buffer.from(src[k],'base64'))]));
   let primary=null;
   if(gate(r,after)){
      const data=A.read(stream),f=P.sections(data,0,codec);assert(!f.error&&f.out[0]?.kind==='partition');
      const raw=Buffer.from(f.out[0].body),g=X.parse(raw,true);
      assert(g.terminated&&!g.error&&g.consumed===g.total&&!g.header.littleEndian);
      const ix=new Map(g.nodes.map(n=>[n.index,n]));
      const W=g.nodes.filter(n=>n.type===101), B=g.nodes.filter(n=>n.type===12), fs=g.nodes.filter(n=>n.type===14);
      const checked=new Set();let cur=W[0]?.values.body,prev=0;
      while(cur&&!checked.has(cur)){
          const body=ix.get(cur);
          assert(body?.type===12&&body.values.previous===prev);
          checked.add(cur); prev=cur;cur=body.values.next;
      }
      assert.equal(cur,0);
      const kinds=fs.map(n=>ix.get(n.values.surface)?.name??'unresolved');
      primary={parsed:true,streamDigest:h(data),expandedDigest:h(raw),worlds:W.length,bodyCount:B.length,rootedBodyCount:checked.size,
         faces:fs.length,edges:g.nodes.filter(n=>n.type===16).length,vertices:g.nodes.filter(n=>n.type===18).length,
         halfCylinderRoster:fs.length===4&&kinds.filter(x=>x==='PLANE').length===3&&kinds.filter(x=>x==='CYLINDER').length===1};
   }
   outs.push({h:r.h,code:r.code,pre:r.sel,old:before,new:after,oldGate:gate(r,before),newGate:gate(r,after),reason:strict[r.h].check,digests:hashes,primary});
}
console.log(JSON.stringify({candidates:jobs.length,cases:outs},null,2));
