'use strict';
const path=require('node:path'),assert=require('node:assert/strict'),readline=require('node:readline');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [READER,MODE,BASE]=process.argv.slice(2);
const R=path.resolve(READER);
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const sha=b=>createHash('sha256').update(b).digest('hex'),key=Buffer.from(P.GUID);
const codecs={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const counts={},rows=[],outcomes={};
const expected=new Map(JSON.parse(require('node:fs').readFileSync(BASE)).frames.map(r=>[r.h+':'+r.i+':'+r.a,r]));
const sourceFiles=new Set([...expected.values()].map(r=>r.h));
function edgeRole(n,N){
  const c=n.values,e=N.get(c.owner),p=N.get(e?.values.fin),m=N.get(p?.values.other);
  const refers=e?.name==='EDGE'&&e.values.curve===n.index;
  const fis=[m,p],fs=fis.map(f=>N.get(N.get(f?.values.loop)?.values.face));
  const bid=e?.values?.owner,body=N.get(bid),bodyOwn=body?.name==='BODY';
  const finPair=refers&&p?.name==='FIN'&&m?.name==='FIN'&&m.values.other===p.index&&
     p.values.sense==='+'&&m.values.sense==='-'&&p.values.edge===e.index&&m.values.edge===e.index;
  const fv=fs.map(f=>f?.name==='FACE'&&[f.values.shell,f.values.front_shell].some(j=>N.get(j)?.values.body===bid));
  const supportsOwned=finPair&&bodyOwn&&fv.every(Boolean)&&
    new Set(fs.map(f=>f.values.surface)).size===2&&c.surface.every(s=>fs.some(f=>f.values.surface===s));
  const ends=finPair&&bodyOwn?fis.map(f=>{
     const vr=N.get(f.values.vertex),q=N.get(vr?.values.point);
     if(vr?.name!=='VERTEX'||vr.values.owner!==bid||q?.name!=='POINT'||q.values.owner!==vr.index)return null;
     return {v:vr.index,p:q.index,xyz:q.values.pvec};
  }):[];
  return {ownerKind:e?.name??null,owner:e?.index??null,refers,finPair,
          secondaryFINs:finPair&&fis.some(f=>Boolean(f.values.curve)),
          body:bodyOwn?bid:null,supportsOwned,faces:fs.map(f=>f?.index??null),ends};
}

function bump(m,k,d=1){m[k]=(m[k]??0)+d;}
function inspect(xt,g){
 const nodes=new Map(g.nodes.map(n=>[n.index,n])),data=g.nodes.filter(n=>n.name==='INTERSECTION_DATA'),
    cs=g.nodes.filter(n=>n.type===38),charts=g.nodes.filter(n=>n.type===40);
 if(!data.length&&!charts.length&&!cs.length)return null;
 const meta={pointers:cs[0]?.pointers,schema:g.edits.filter(x=>[38,40,41,204].includes(x.type)),
             near:data.slice(0,3).map(n=>g.nodes.slice(g.nodes.indexOf(n)-4,g.nodes.indexOf(n)+3).map(k=>[k.index,k.name,k.length]))};
 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const words=(a,z)=>xt.subarray(a,z).toString('hex');
 const span=(n,label)=>{const s=spans.get(n.index+':'+label);
   if(!s)return null;
   return {at:s.start,end:s.end,count:n.length,word:words(s.start,s.end)};
 };
 const refs=new Map();
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.name,n.index,p.field]);
 }
 const C=cs.map(n=>{
   const q=n.values;
   const v=nodes.get(q.chart);
   return {index:n.index,pointers:n.pointers,sense:q.sense,edgeRole:edgeRole(n,nodes),
      chart:v?.name==='CHART'?{index:v.index,chartCount:v.values.chart_count,n:v.length,parsedXYZMatches:v.values.hvec.every((a,j)=>a.length===3&&a.every((w,k)=>Object.is(w,xt.readDoubleBE(spans.get(v.index+':CHART.hvec').start+24*j+8*k)))),position:span(v,'CHART.hvec')}:null,
      limits:[q.start,q.end].map(i=>{const p=nodes.get(i);return p?.name==='LIMIT'?{index:i,type:p.values.type,n:p.length,position:span(p,'LIMIT.hvec')}:null;}),
      surfaces:q.surface?.map(i=>{const p=nodes.get(i);return {index:i,kind:p?.name,values:p?.values};})};
 });
 return {meta,C,data:data.map(n=>({index:n.index,refs:refs.get(n.index)??[],type:n.values.uv_type,typeSpan:span(n,'INTERSECTION_DATA.uv_type'),values:span(n,'INTERSECTION_DATA.values')})),
 charts:charts.map(n=>[n.index,refs.get(n.index)??[]])};
}
async function main(){
 for await(const l of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
    const [h,i,c,data]=JSON.parse(l),b=Buffer.from(data,'base64');
    if(!sourceFiles.has(h))continue;
    bump(counts,'numbered feature streams');
    let rf;
    for(let q=b.indexOf(key);q>=0;q=b.indexOf(key,q+1)){
        if(q<4)continue;
        const a=q-4,end=q+b.readUInt32LE(a);
        if(end>b.length||end-q>8388608)continue;
        const p=P.sections(b.subarray(0,end),a,codecs);
        if(p.error||p.out.length!==1)continue;
        const [s]=p.out;
        if(s.kind!=='plain'&&s.kind!=='partition')continue;
        const t=Buffer.from(s.body),g=X.parse(t,true);
        if(g.error||!g.terminated||g.consumed!==g.total)continue;
        bump(counts,'complete native frames');
        if(g.header.littleEndian||g.header.isBase){bump(outcomes,'other native header form');continue;}
        const k=h+':'+i+':'+a,old=expected.get(k);
        if(!old)continue;
        assert(old.end===end&&old.c===c&&old.rf===(rf??=sha(b))&&old.expanded===sha(t)&&old.width===t.length&&old.schema===g.header.schema);
        expected.delete(k);
        const nested=inspect(t,g);
        assert(nested&&nested.C.length===old.records.length);
        if(nested)rows.push({h,i,c,a,end,rf,width:t.length,expanded:old.expanded,schema:g.header.schema,...nested});

    }
 }
 assert.equal(expected.size,0);
 console.log(JSON.stringify({counts,outcomes,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)}));
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
