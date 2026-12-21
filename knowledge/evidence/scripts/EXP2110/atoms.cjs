'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),{delta}=require(S+'/EXP659/delta_with_forks.cjs');
const digest=b=>createHash('sha256').update(b).digest('hex');
const h=JSON.parse(fs.readFileSync(S+'/EXP1682/proof.json')).streams.find(r=>r.h.startsWith('300f9732')).h;
let input=null;
for(const x of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(x)||x.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,x));
 if(digest(b)===h){input=b;break;}
}
assert(input);
const A=L.archive(input),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
assert.equal(A.code,7000);
const out=[];
for(const cfg of [0,1]){
 const [n,...rest]=A.names.filter(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
 });
 assert(n&&!rest.length);
 const stream=A.read(n),p=P.sections(stream,0,codec);
 assert(!p.error&&p.out[0].kind==='partition'&&p.out[1].kind==='deltas'&&p.out.length===2);
 const B=Buffer.from(p.out[0].body),D=Buffer.from(p.out[1].body),g=X.parse(B,true);
 assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
 const baseSpans=new Map(g.spans.filter(s=>s.label==='INT_VALUES.values').map(x=>[x.node,x]));
 const found=[],states=[];
 const eSpans=g.spans.filter(s=>s.label==='node_index'); assert.equal(eSpans.length,g.nodes.length);
 const baseNodes=new Map(g.nodes.map((n,j)=>[n.index,eSpans[j]]));
 const sourceSpans=new Map(g.spans.map(t=>[t.node+':'+t.label,t]));
 const rawParts=[];
 function dyn(x){return typeof x.pointerTags==='object';}
 function rawNode(t){
    return [t.type,t.index,t.start,dyn(t)];
 }
 function inspect(id,fork,nodes){
    const attrs=[];
    for(const x of nodes.values()){
      if(x.type!==81||nodes.get(x.values.owner)?.type!==12)continue;
      const d=nodes.get(x.values.definition),m=nodes.get(d?.values?.identifier);
      const t=Array.isArray(m?.values.string)?m.values.string.join(''):m?.values.string;
      if(d?.type!==80||m?.type!==79||t!=='ATOM_ID_2001')continue;
      const v=x.values.fields.map(k=>nodes.get(k)).filter(k=>k?.type===82);
      if(v.length!==1||v[0].length!==1||v[0].values.values.length!==1)continue;
      const q0=v[0],value=q0.values.values[0],deltaNode=typeof q0.pointerTags==='object';
      attrs.push({body:x.values.owner,value,node:q0.index,a:deltaNode?q0.start:baseSpans.get(q0.index).start,deltaNode,src:q0.start});
    }
    const W=[...nodes.values()].filter(x=>x.type===101);let body=W.length===1?W[0].values.body:null,walk=[],seen=new Set();
    while(body&&nodes.get(body)?.type===12&&!seen.has(body)){
       const k=nodes.get(body);
       assert(k.values.owner===W[0].index&&k.values.previous===(walk.at(-1)??0));
       walk.push(body);seen.add(body);body=k.values.next;
    }
    assert(body===null||Number.isInteger(body));
    const complete=body===0&&walk.length===[...nodes.values()].filter(x=>x.type===12).length;
    const scope=attrs;
    {
       found.push(...scope);
       states.push({id,fork,complete,rootedBodyCount:walk.length,rootedOrder:complete?walk.flatMap(b=>scope.filter(t=>t.body===b).map(t=>t.value)):null,atoms:scope});
    }
 }
 inspect(null,false,new Map(g.nodes.map(v=>[v.index,v])));
 process.env.DETAIL='1';
 delete process.env.FORK_POST;
 let main=0,forks=0;
 const r=delta(D,{bytes:B,parsed:g},X,(s,LIVE)=>{
    const fork=s.header[4]===1;
    if(fork)forks++; else main++;
    inspect(s.id,fork,LIVE);
 });
 assert(!r.error&&r.covered===D.length&&!Object.keys(r.mismatch??{}).length);
 const nativeDelta=new Map(r.spans.filter(x=>typeof x[2]==='number').map(x=>[x[0],x]));
 const rawdelta=new Map(r.spans.filter(x=>x[2]===82).map(x=>[x[0],x]));
 function simplePointer(bytes,a,b){
    const lo=bytes.readInt16BE(a);
    if(lo>0){assert.equal(b-a,2);return lo-1;}
    assert(lo<0&&b-a===4&&bytes.readInt16BE(a+2)>0);
    return bytes.readInt16BE(a+2)*32767-lo-1;
 }
 function physical(nd,name){
    const [type,index,start,inDelta]=nd, bytes=inDelta?D:B;
    assert.equal(bytes.readInt16BE(start),type);
    let a,b;
    if(inDelta){
       const k=nativeDelta.get(start);
       assert(k&&k[2]===type&&k[3]===index);
       const lo=bytes.readInt16BE(k[4]-2),hi=bytes.readInt16BE(k[4]-4);
       assert((lo>0&&lo-1===index)!==(lo>0&&hi<0&&lo*32767-hi-1===index));
       const p=k[5].find(r=>r[2]===name);
       assert(p); [a,b]=p;
    }else{
       const n=baseNodes.get(index);
       assert.equal(simplePointer(bytes,n.start,n.end),index);
       const hit=sourceSpans.get(index+':'+({79:'ATT_DEF_ID',80:'ATTRIB_DEF',81:'ATTRIBUTE'})[type]+'.'+name);
       assert(hit);a=hit.start;b=hit.end;
    }
    return [bytes,a,b,inDelta];
 }
 function exactPtr(nd,name,target){
    const [bs,a,b,flag]=physical(nd,name),end=flag?b-1:b;
    if(flag)assert(bs[end]<2);
    assert.equal(simplePointer(bs,a,end),target);
 }
 for(const [atom,owner,def,name,i,j,k]of rawParts){
    exactPtr(owner,'owner',j);exactPtr(owner,'definition',i);exactPtr(def,'identifier',k);
    const [v,s,e]=physical(name,'string');
    const nameBytes=Buffer.from('ATOM_ID_2001','ascii');
    assert(v.subarray(s,e).equals(nameBytes)||v.subarray(s,e-1).equals(nameBytes)&&v[e-1]===0);
 }
 for(const q of found){
    if(!q.deltaNode){
       const t=baseSpans.get(q.node);assert(t&&t.end-t.start===4&&B.readInt16BE(q.src)===82&&q.value===B.readInt32BE(q.a));
    }else{
       const t=rawdelta.get(q.src);assert(t&&t[3]===q.node&&D.readInt16BE(q.src)===82);
       const [a,e]=t[5].find(k=>k[2]==='values');
       assert(e-a===4&&D.readInt32BE(a)===q.value);q.a=a;
    }
 }
 out.push({h,cfg,stream:digest(stream),base:digest(B),history:digest(D),main,forks,states});
}
console.log(JSON.stringify(out));
