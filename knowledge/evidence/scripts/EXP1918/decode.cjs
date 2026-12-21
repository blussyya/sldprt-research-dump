'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,N,MAN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),{delta}=require(S+'/EXP659/delta_with_forks.cjs');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex'), codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const buf=Buffer.alloc(8);
process.env.DETAIL='1';
delete process.env.FORK_POST;
function clean(v){
    if(typeof v==='number'){buf.writeDoubleBE(v);return ['f64',buf.toString('hex')];}
    if(Array.isArray(v))return v.map(clean);
    if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).sort().map(k=>[k,clean(v[k])]));
    return v;
}
const out=[];
for(const q of JSON.parse(fs.readFileSync(MAN))){
    const fileBytes=fs.readFileSync(path.join(N,q.h+'.sldprt'));assert.equal(sha(fileBytes),q.h);
    const A=L.archive(fileBytes);assert.equal(A.code,q.code);
    const raw=[];
    const subjects=q.checkedIds.map((cfg,i)=>{
      const expect=q.sources[i];assert.equal(expect.id,cfg);
      const names=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));
      assert.equal(names.length,1);
      const b=A.read(names[0]);assert.equal(sha(b),expect.rawHash);
      const p=P.sections(b,0,codec);
      assert(!p.error&&p.out.length===2&&p.out[1].kind==='deltas');
      const v=Buffer.from(p.out[0].body), d=Buffer.from(p.out[1].body);
      assert(sha(v)===expect.frames[0][4]&&sha(d)===expect.frames[1][4]);
      raw.push(d);
      const G=X.parse(v,true), steps=[];
      assert(G.terminated&&!G.error&&G.consumed===G.total);
      const t=delta(d,{bytes:v,parsed:G},X,(state,live)=>{
          const order=[...live.values()].sort((a,b)=>a.index-b.index);
          const rawState=order.map(n=>[n.index,n.type,clean(n.values)]);
          const gState=rawState.filter(([,t])=>[12,13,14,15,16,17,18,19,29,30,31,32,38,50,51,52,53,54,56,59,60,67,68,124,125,126,127,128,129,133,134,135,136,137,138,141].includes(t));
          steps.push([state.id,live.size,sha(JSON.stringify(rawState)),sha(JSON.stringify(gState))]);
      });
      const diff=q.deltaDifferenceRanges.map(([a,b])=>{
           const found=t.spans?.filter(x=>x[0]<=a&&b<=x[1])??[];
           return [a,b,found.map(x=>[x[2],x[3]??null,(x[5]??[]).filter(f=>f[0]<=a&&b<=f[1]).map(f=>[f[2],f[3]])])];
      });
      const changes=q.deltaDifferenceRanges.map(([l,z])=>{
           const [span]=t.spans.filter(x=>x[0]<=l&&z<=x[1]);
           assert(span[2]==='stage');
           const stage=t.stages.find(x=>x.id===span[3]);
           assert(stage&&stage.p===span[0]);
           const from=span[1]-21;
           const a=[from,from+4,from+8,from+12,from+16,from+17];
           const e=[...a.slice(1),span[1]];
           const j=a.findIndex((p,i)=>p<=l&&z<=e[i]);
           assert(j>=0);
           const x=e[j]-a[j]===4?d.readInt32BE(a[j]):d.readUInt8(a[j]);
           assert.equal(x,stage.header[j]);
           return [stage.id,j,a[j],e[j],l,z,x];
      });
      return {id:cfg,error:t.error??null,covered:t.covered,visited:t.visited??null,mismatch:t.mismatch??null,steps,diff,changes};
    });
    const diffCount=raw[0].reduce((n,v,i)=>n+(v!==raw[1][i]),0);
    assert(raw[0].length===raw[1].length&&diffCount===q.changedExpandedDeltaBytes);
    out.push({h:q.h,subjects});
}
console.log(JSON.stringify(out));
