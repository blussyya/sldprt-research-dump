'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,CHECK]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};

function extract(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const span=(n,label)=>{
    const s=spans.get(n.index+':'+label), word=xt.subarray(s.start,s.end).toString('hex');
    return {at:s.start,end:s.end,count:n.length,word};
 };
 const incoming=new Map();
 for(const n of g.nodes)for(const q of n.pointers){
    if(!incoming.has(q.target))incoming.set(q.target,[]);
    incoming.get(q.target).push([n.name,n.index,q.field]);
 }
 const C=[],data=[],counts={};
 for(const d of g.nodes){
    if(d.name!=='INTERSECTION_DATA')continue;
    bump(counts,'allCompanions');
    const ty=d.values.uv_type,refs=incoming.get(d.index);
    if(refs?.length!==1||refs[0][0]!=='INTERSECTION'||refs[0][2]!=='intersection_data'||![3,4].includes(ty))continue;
    const c=by.get(refs[0][1]),a=by.get(c.values.chart),ordered=c.values.surface?.map(p=>by.get(p));
    if(a?.name!=='CHART'||ordered?.length!==2||ordered.some(s=>!s))continue;
    const n=a.length,w=ty===3?2:4,pos=span(a,'CHART.hvec'),uv=span(d,'INTERSECTION_DATA.values');
    if(!(n>0&&n===a.values.chart_count&&pos.end-pos.at===24*n&&[w*n,w*(n+1)].includes(d.length)))continue;
    if(uv.end-uv.at!==d.length*8)continue;
    if(ty===3&&!(ordered[0].name==='BLEND_BOUND'&&['CONE','CYLINDER'].includes(ordered[1].name)))continue;
    assert(a.values.hvec.every((row,j)=>row.length===3&&row.every((q,k)=>Object.is(q,xt.readDoubleBE(pos.at+24*j+8*k)))));
    const surfaces=ordered.map(s=>{
       const raw={};
       if(['PLANE','CYLINDER','CONE'].includes(s.name))for(const k of ['pvec',s.name==='PLANE'?'normal':'axis','x_axis']){
          raw[k]=span(s,s.name+'.'+k);
          assert(raw[k].end-raw[k].at===24&&s.values[k].every((q,i)=>Object.is(q,xt.readDoubleBE(raw[k].at+8*i))));
       }
       return {index:s.index,kind:s.name,values:s.values,raw};
    });
    C.push({index:c.index,chart:{index:a.index,chartCount:n,n,parsedXYZMatches:true,position:pos},surfaces});
    data.push({index:d.index,refs,type:ty,values:uv});
 }
 return {C,data,counts};
}
const rows=[],totals={};
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.filter(q=>q.group==='net').map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined){bump(totals,'unselected');continue;}
 const A=L.archive(raw);
 assert.equal(A.code,q.code);
 const name=A.names.find(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
 });
 if(!name){bump(totals,'missingPartition');continue;}
 const stream=A.read(name),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){
   bump(totals,'unsupportedPartition');continue;
 }
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    bump(totals,'unsupportedTransmit');continue;
 }
 bump(totals,'complete');
 const b=extract(bytes,g);
 bump(totals,'companionNodes',b.counts.allCompanions??0);
 bump(totals,'pairedCompactCharts',b.data.length);
 if(b.data.length) rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,C:b.C,data:b.data});
}
assert.equal(wanted.size,0);
console.error(JSON.stringify(totals));
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
