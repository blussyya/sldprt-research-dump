'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {Reader}=require('../EXP079/archive');
require('../EXP079/classes');
const names=new Set([
 'moDerivedEdgeIdRep_c','moFR_c','moLeftTrimEdgeIdRep_c','moEndFaceSurfIdRep_c',
 'moPLineSurfIdRep_c','moFromSktEntSurfIdRep_c','moRadiateEdgeIdRep_c','moPLineProjIdRep_c',
 'moSimpleEdgeIdRep_c','moSegmEdgeIdRep_c','moSimpleSurfIdRep_c','moBottomEdgeIdRep_c',
]);
const AT=4356,END=6160,DOC=59;
const frLiteral=Buffer.from('ffff010006006d6f46525f63','hex');
const topPattern=Buffer.from('da80d800dc80de00150000003ed33457','hex');
const expected=[218,220,223,227,234,237,242,253,260,313,326,337];

function legacyObject(b,p,seed){
 const R=new Reader(b,seed,{[DOC]:'moExtObject_c'});
 R.legacy=true;R.saveCode=6000;R.p=p;
 return R;
}

function span(M,start,end,label){
 assert(start<end);
 M.push([start,end,label]);
}

function readList(b,seed){
 const r=legacyObject(b,AT,seed),rows=[],fields=[];
 const count=b.readUInt16LE(AT-2);assert.equal(count,23);
 const headers=[AT];
 for(let p=b.indexOf(topPattern,AT);p>=0&&p<END;p=b.indexOf(topPattern,p+topPattern.length))headers.push(p);
 assert.equal(headers.length,count);
 span(fields,AT-2,AT,'wrapperCount');
 const nextFr=a=>b.subarray(a,a+2).equals(Buffer.from([0xdc,0x80]))||b.subarray(a,a+12).equals(frLiteral);
 let previous=AT;
 while(r.p<END){
  const p=r.p,t=b.readUInt16LE(p),w=b.readUInt16LE(p+2);
  let c=null,tagEnd;
  if(t===65535&&w===1){
   const n=b.readUInt16LE(p+4),name=b.subarray(p+6,p+6+n).toString('ascii');
   assert(names.has(name),'unchecked declaration in derived edge list at '+p);
   c={name,schema:1,index:r.next++};
   r.classes.set(c.index,c);tagEnd=p+6+n;
  }else if(t>=0x8000&&t<0xffff&&(w===0||w===216)&&nextFr(p+4)){
   c=r.classes.get(t&0x7fff);
   assert(c,'missing short class in derived edge list at '+p);
   tagEnd=p+2;
  }
  if(!c){r.p++;continue;}
  assert(c.name!=='moFR_c');
  const context=b.readUInt16LE(tagEnd),frAt=tagEnd+2;
  assert((context===0||context===216)&&nextFr(frAt));
  if(previous<p)span(fields,previous,p,'representationTailUnknown');
  span(fields,p,tagEnd,'representationClass');
  span(fields,tagEnd,frAt,'representationContext');
  const index=r.next++;
  r.p=frAt;
  const f=r.object('typed source feature');
  assert.equal(f.class,'moFR_c');
  const doc=f.ext?.ref??f.ext?.index,docAt=frAt+(b.readUInt16LE(frAt)===65535?12:2);
  span(fields,frAt,docAt,'featureRefClass');
  const linkAt=r.p-8;
  const o={at:p,end:r.p,index,name:c.name,context,feature:f.feature,stamp:f.stamp,doc,linkAt};
  if(f.ext?.class==='moExtObject_c'){
   const e=f.ext;
   assert.equal(docAt,e.at);assert.equal(e.end,linkAt);
   const r0=legacyObject(b,e.at+30,0);
   assert.equal(r0.str(),e.config);
   o.document={index:e.index,at:e.at,end:e.end,config:e.config,pathSlot:e.h[0].ref,nameSlot:e.h[1].ref};
   span(fields,e.at,e.at+2,'documentClass');
   span(fields,e.at+2,e.at+6,'documentStringHandles');
   span(fields,e.at+6,e.at+9,'documentFlagsUnknown');
   span(fields,e.at+9,e.at+13,'documentStamp');
   span(fields,e.at+13,e.at+30,'documentPrefixUnknown');
   span(fields,e.at+30,r0.p,'documentConfiguration');
   span(fields,r0.p,e.end,'documentTailUnknown');
  }else{
   assert.equal(docAt+2,linkAt);
   assert(r.objects.get(doc)?.class==='moExtObject_c');
   span(fields,docAt,linkAt,'documentReuseIndex');
  }
  span(fields,linkAt,linkAt+4,'sourceFeatureIndex');
  span(fields,linkAt+4,linkAt+8,'sourceFeatureStamp');
  previous=r.p;rows.push(o);
 }
 if(previous<END)span(fields,previous,END,'representationTailUnknown');
 assert.equal(r.p,END);
 const local=rows.filter(x=>x.context===216&&x.doc===222&&x.feature===21);
 const external=rows.filter(x=>x.context===0&&x.doc===226);
 assert.deepEqual(local.map(x=>x.at),headers);
 assert.equal(new Set(local.map(x=>x.stamp)).size,1);
 assert.equal(external.length,41);
 assert.equal(new Set(external.map(x=>x.feature)).size,13);
 assert.equal(rows.length,64);
 assert.deepEqual([...r.classes.keys()],expected);
 assert(b.subarray(END,END+18).equals(Buffer.from('ffff01000c006d6f536f6c69645265665f77','hex')));
 assert(fields.every(([a,z],i)=>a===(i?fields[i-1][1]:AT-2)&&z<=END));
 assert.equal(fields.at(-1)[1],END);
 return {start:AT-2,end:END,count,classes:[...r.classes.values()],nextObserved:r.next,
         localWrappers:local.length,foreignNameObjects:external.length,rows,fields};
}

function alternate(raw,map,id){
 const a=[];
 for(const [x,y,k,stream,u] of map.spans){
  if(stream!==id)continue;
  if(k==='stream'||k==='miniStream')a.push([u,raw.subarray(x,y)]);
  else if(k==='deflate')a.push([0,z.inflateRawSync(raw.subarray(x,y))]);
 }
 return Buffer.concat(a.sort((x,y)=>x[0]-y[0]).map(x=>x[1]));
}

const out=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(raw).digest('hex');
 if(!h.startsWith('f666f342'))continue;
 const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 assert.equal(m.version,6000);
 const X=P.streams(raw),b=Buffer.from(X['Config-0-ResolvedFeatures']);
 assert(alternate(raw,m,17).equals(b));
 const a=readList(b,218);
 for(const wrong of [217,219])assert.throws(()=>readList(b,wrong));
 const owner=legacyObject(b,4175,0),label=owner.str();
 assert.equal(label,'Stock-head_design-1');owner.u32();owner.u32();assert.equal(owner.u32(),21);
 const section=P.sections(X['Config-0-Partition'],0).out[0];
 const parsed=XT.parse(section.body,true);
 assert(!parsed.error&&topology(parsed).errors.length===0);
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),A=new Map();
 for(const n of parsed.nodes.filter(n=>n.type===81)){
  const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!A.has(n.values.owner))A.set(n.values.owner,{});
  A.get(n.values.owner)[name]=v[0];
 }
 const [[body,owned],...others]=[...A].filter(([,x])=>x.LAST_BODY_MODIFYING_FEATURE_ID===21);
 assert.equal(others.length,0);
 const model=build(parsed),faces=model.faces.filter(f=>f.body===body).length;
 assert(owned.ATOM_ID_2001===101&&faces===732);
 out.push({file:h,version:m.version,stream:17,owner:21,native:{body,atom:101,faces},...a});
 break;
}
assert.equal(out.length,1);
console.log(JSON.stringify(out[0],null,2));
