'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,O]=process.argv.slice(2).map(p=>path.resolve(p));
const a=require(S+'/EXP1284/native_selection.cjs').library(R,S), P=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const SHA=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const roster=JSON.parse(fs.readFileSync(S+'/EXP1926/final.json')).eligible;
assert.equal(roster.length,2);
const find=new Map(roster.map(q=>[q.h,q]));
const results=[];
for(const f of fs.readdirSync(O,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='not-a-part'||k==='.git'))continue;
    const bytes=fs.readFileSync(path.join(O,f)),h=SHA(bytes),q=find.get(h);
    if(!q)continue;find.delete(h);
    const arc=a.archive(bytes);
    assert.equal(q.code,arc.code);
    const names=arc.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+q.config+'-Partition$','i').test(n));
    assert.equal(names.length,1);
    const stream=arc.read(names[0]);assert.equal(SHA(stream),q.stream);
    const part=P.sections(stream,0,codec);assert(!part.error&&part.out[0].kind==='partition');
    const b=Buffer.from(part.out[0].body);assert.equal(SHA(b),q.expanded);
    const g=X.parse(b,true);assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
    let cursor=0;
    for(const s of g.spans){assert(cursor===s.start&&s.end>=s.start);cursor=s.end;}
    assert.equal(cursor,b.length);
    const by={};for(const s of g.spans)if(s.node)(by[s.node]??=[]).push(s);
    const fields=g.nodes.map(n=>[n.index,n.name,n.type,n.start,n.end,by[n.index].map(s=>[s.label,s.kind??null,s.end-s.start,SHA(b.subarray(s.start,s.end)),['p','d','f'].includes(s.kind)?s.value??null:null])]);
    const outer=g.spans.filter(s=>!s.node).map(s=>[s.label,s.kind??null,s.end-s.start,SHA(b.subarray(s.start,s.end))]);
    const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
    assert(part.out.length===2&&part.out[1].kind==='deltas');
    const history=[];
    const stamped=n=>[n.id,n.ins,n.del,n.repl,n.live,n.to,n.prev,n.header[4]];
    const bodyBoundary=new Set([13,14,15,16,17,18,29,30,31,50,51]);
    const omit=new Set(['node_id','attributes_groups','attribute_chains']);
    const f64=Buffer.alloc(8);
    function bits(v){if(typeof v==='number'){f64.writeDoubleBE(v);return f64.toString('hex');}
      if(Array.isArray(v))return v.map(bits);return v;}
    function summarize(nodes,stage){
       const live=[...nodes.values()].sort((a,b)=>a.index-b.index);
       const boundaries=live.filter(n=>bodyBoundary.has(n.type)).map(n=>[n.index,n.type,Object.keys(n.values).sort().filter(k=>!omit.has(k)).map(k=>[k,bits(n.values[k])])]);
       const c={};for(const n of live)c[n.name]=(c[n.name]??0)+1;
       return [stage?.id??null,c,SHA(JSON.stringify(boundaries))];
    }
    const initial=summarize(new Map(g.nodes.map(n=>[n.index,n])),null);
    const d=delta(Buffer.from(part.out[1].body),{bytes:b,parsed:g},X,(st,n)=>history.push(summarize(n,st)));
    assert(!d.error&&d.covered===part.out[1].body.length&&!Object.keys(d.mismatch??{}).length);
    const N=new Map(g.nodes.map(n=>[n.index,n]));
    const attr=[];
    for(const n of g.nodes.filter(r=>r.type===81)){
      const def=N.get(n.values.definition), id=N.get(def.values.identifier), owner=N.get(n.values.owner);
      assert(def.type===80&&id.type===79&&owner);
      const string=id.values.string;
      const wellKnown=['FACE_ID_2001','EDGE_ID_2001','ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM','LAST_BODY_MODIFYING_FEATURE_ID'].includes(string);
      attr.push([n.index,n.values.fields,owner.index,owner.name,wellKnown?string:SHA(JSON.stringify(string))]);
    }
    results.push({h,code:q.code,length:b.length,sections:part.out.map(f=>[f.kind,f.body.length]),fields,outer,stages:d.stages.map(stamped),history,initial,attr});
}
assert.equal(find.size,0);
console.log(JSON.stringify(results.sort((a,b)=>a.code-b.code)))
