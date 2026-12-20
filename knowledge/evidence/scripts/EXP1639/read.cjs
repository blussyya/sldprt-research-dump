'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto'), {inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ORI,NET,PROOF,MODE]=process.argv.slice(2).map((x,i)=>i<5?path.resolve(x):x);
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const hash=b=>createHash('sha256').update(b).digest('hex');
const report=JSON.parse(fs.readFileSync(PROOF));
const input=new Map(report.rows.filter(q=>q.sel?.selected===0).map(q=>[q.h,q]));
const a=JSON.parse(fs.readFileSync(S+'/EXP1628/ambient-80.json'));
const b=JSON.parse(fs.readFileSync(S+'/EXP1632/joins-proof.json'));
const c=JSON.parse(fs.readFileSync(S+'/EXP1637/proof.json'));
const cases=a.map(q=>({h:q.h,edge:q.edge,type:'INTERSECTION',case:'tangent limit',
    curve:q.curve,pointsPresent:true})).concat(
  b.map(q=>({h:q.h,edge:q.edge,case:'saddle graph',byRaw:q.rawEdge,expectedVertices:q.rawVertexIndices,
    type:'INTERSECTION',pointsPresent:true})),
  c.row.filter(r=>r.type==='CIRCLE').map(q=>({h:c.file,edge:q.edge,case:'mixed planar loop',byRaw:q.edge,curve:q.curve,
    rawVertexSet:q.vertices,type:'CIRCLE',pointsPresent:true})));
const byFile=new Map();
for(const q of cases){
  const f=input.get(q.h);
  assert(f&&f.sel.selected===0);
  if(MODE==='original'&&f.group!=='original'||MODE==='net'&&f.group!=='net')continue;
  if(!byFile.has(q.h))byFile.set(q.h,[]);
  byFile.get(q.h).push(q);
}
const out=[];
for(const [mode,root] of [['original',ORI],['net',NET]]){
  if(mode!==MODE&&MODE!=='all')continue;
  for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),expected=byFile.get(h);
    if(!expected)continue;
    byFile.delete(h);
    const doc=input.get(h);
    assert.equal(doc.group,mode);
    const A=L.archive(raw),n=A.exact('Config-0-Partition')??A.exact('Partition');
    assert(n&&/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
    const stream=A.read(n),sections=P.sections(stream,0,{inflate:inflateSync,inflateRaw:inflateRawSync});
    assert(!sections.error);
    const sec=sections.out.find(s=>s.kind==='partition');assert(sec);
    const bytes=Buffer.from(sec.body),parsed=X.parse(bytes,true);
    assert(!parsed.error&&parsed.terminated&&parsed.total===parsed.consumed);
    const N=new Map(parsed.nodes.map(n=>[n.index,n])),F=new Map();
    const labels=/^(?:VERTEX|EDGE|FACE)\.tolerance$|^BODY\.res_(?:linear|size)$|^CHART\.(?:chordal_error|angular_error|parameter_error)$/;
    for(const z of parsed.spans.filter(q=>labels.test(q.label))){
      const k=z.node+':'+z.label;
      if(!F.has(k))F.set(k,[]);
      F.get(k).push(z);
    }
    const describe=(q,k)=>{
      if(!q||!Object.hasOwn(q.values,k))return {state:'omitted'};
      return (F.get(q.index+':'+q.name+'.'+k)??[]).flatMap(z=>{
        const v=Array.isArray(z.value)?z.value:[z.value];
        assert.equal(z.end-z.start,8*v.length);
        return v.map((x,i)=>{
          const at=z.start+8*i,b=bytes.subarray(at,at+8);
          const d=parsed.header.littleEndian?b.readDoubleLE():b.readDoubleBE();
          assert(x===null?d===-3.14158e13:Object.is(d,x));
          const shiftedOffsets=[-4,-2,2,4].filter(j=>at+j>=0&&at+j+8<=bytes.length&&b.equals(bytes.subarray(at+j,at+j+8)));
          return {at,word:b.toString('hex'),shiftedOffsets,state:x===null?'null':d===0?'zero':d>0?'positive':'negative'};
        });
      });
    };
    const faceBody=q=>N.get(q.values.shell)?.values.body??N.get(q.values.front_shell)?.values.body;
    for(const q of expected){
      const sel=parsed.nodes.filter(e=>e.name==='EDGE'&&(q.byRaw===undefined?e.values.node_id===q.edge:e.index===q.byRaw));
      const fits=sel.filter(e=>{const x=N.get(e.values.curve);return x?.name===q.type&&(q.curve===undefined||[x.index,x.values.node_id].includes(q.curve));});
      assert.equal(fits.length,1);
      const [e]=fits;
      const curve=N.get(e.values.curve),p=N.get(e.values.fin),m=N.get(p.values.other);
      assert(p.name==='FIN'&&m.name==='FIN'&&p.values.sense==='+'&&m.values.sense==='-'&&m.values.other===p.index);
      assert(e.index===p.values.edge&&e.index===m.values.edge&&!p.values.curve&&!m.values.curve);
      const fs=[p,m].map(t=>N.get(N.get(t.values.loop)?.values.face));
      const vs=[m,p].map(t=>N.get(t.values.vertex));
      const owner=N.get(e.values.owner);
      assert(owner?.name==='BODY'&&fs.every(f=>f?.name==='FACE'&&faceBody(f)===owner.index)&&vs.every(v=>v?.name==='VERTEX'&&v.values.owner===owner.index));
      if(q.expectedVertices)assert.deepEqual(vs.map(v=>v.index),q.expectedVertices);
      if(q.rawVertexSet)assert.deepEqual(vs.map(v=>v.index).sort((a,b)=>a-b),q.rawVertexSet.slice().sort((a,b)=>a-b));
      const chart=curve.name==='INTERSECTION'?N.get(curve.values.chart):null;
      if(chart)assert.equal(chart.name,'CHART');
      const row={h,config:0,code:doc.code,nativePartitionSHA256:hash(bytes),byteOrder:parsed.header.littleEndian?'le':'be',
       edge:q.edge,rawEdge:e.index,rawMembership:L.bodies(parsed).find(v=>v.ptr===owner.index)?.member??null,
       rawBody:owner.index,rawFaces:fs.map(f=>f.index),rawVertices:vs.map(v=>v.index),vertexNodeIDs:vs.map(v=>v.values.node_id),
       rawChart:chart?.index??null,bodyType:owner.values.body_type,bodyState:owner.values.state,
       fields:{edge:describe(e,'tolerance'),vertex:vs.map(v=>describe(v,'tolerance')),face:fs.map(f=>describe(f,'tolerance')),
        bodySize:describe(owner,'res_size'),bodyLinear:describe(owner,'res_linear'),
        chartChordal:describe(chart,'chordal_error'),chartAngular:describe(chart,'angular_error'),chartParameter:describe(chart,'parameter_error')}};
      assert(row.fields.edge.length===1&&row.fields.vertex.every(v=>v.length===1)&&row.fields.face.every(v=>v.length===1));
      out.push(row);
    }
  }
}
assert(!byFile.size);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
