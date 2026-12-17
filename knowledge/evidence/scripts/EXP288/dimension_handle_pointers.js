'use strict';
const fs=require('node:fs'), p=require('node:path'), Z=require('node:zlib');
const {createHash}=require('node:crypto');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(p.join(source,'src/parasolid/partition.js'));
const {Reader,READ}=require('../EXP079/archive');
const {readConfig0}=require('../EXP079/config0');
require('../EXP079/classes');
const legacyReads={...READ};
const classFile=require.resolve('../EXP079/classes');
let classes=fs.readFileSync(classFile,'utf8');
const settings=require('./archive_widths.json');
assert.equal(createHash('sha256').update(classes).digest('hex'),settings.sha256);
for (const [before,after] of settings.edits) {
  assert.equal(classes.split(before).length,2);
  classes=classes.replace(before,after);
}
vm.compileFunction(classes,['require'])(createRequire(classFile));
const originalNode=READ['@node'];
READ['@node']=function node(r,o,noName){
 if(r.saveCode===undefined)return originalNode(r,o,noName);
 const code=r.saveCode;
 o.name=noName?'':r.str();
 o.a=r.u32();o.flags=r.u32();o.id=r.u32();
 if(code<6000){
  if(o.id===0xffffffff&&!noName){o.short=true;o.d=r.u16();return;}
  o.b=r.u32();
 }else{
  o.b=r.u32();
  if(code>=10000)o.comment=r.str();
  if(o.id===0xffffffff&&!noName){o.short=true;o.d=r.u16();return;}
  o.c=r.u32();
 }
 o.d=r.u16();
 const n=r.u16();o.children=[];
 for(let i=0;i<n;i++)o.children.push(r.object('feature children'));
 o.e=r.bytes(12).toString('hex');o.order=r.u32();o.f=r.u8();o.g=r.u32();
 o.created={version:r.u32(),build:r.u32()};
 o.modified={version:r.u32(),x:r.f64(),build:r.u32()};
 o.h=r.u16();o.str2=r.str();
 o.tail=r.bytes(54).toString('hex');
 o.two=r.u16();r.expect(2,o.two,'terminal feature word');
 if(code>=10000)o.tailExtra1=r.u32();
 if(code>=11000){o.tailExtra2=r.u32();r.expect(1,o.tailExtra2,'feature tail marker');}
 if(r.nodeNoState){r.nodeNoState=false;return;}
 o.state=r.u32();
};
function feature(r,o){
 o.node=r.object('feature node');
 if(!o.node){o.node={inline:true};READ['@node'](r,o.node,true);}
 Object.assign(o,{name:o.node.name,id:o.node.id,flags:o.node.flags});
}
for(const c of ['moCommentsFolder_c','moSensorFolder_c','moDocsFolder_c','moInkMarkupFolder_c','moEqnFolder_c']){
 READ[c]=(r,o)=>{
  feature(r,o);
  if(r.saveCode>=11000)o.x=r.u32();
  if(c==='moInkMarkupFolder_c'&&r.b.readUInt16LE(r.p)<0x7fff&&r.b.readUInt32LE(r.p+2)===0x1ffff)o.next=r.object('markup reference');
 };
}
READ.moFavoriteFolder_c=(r,o)=>{
 feature(r,o);const code=r.saveCode;
 o.x=code<8000?[r.u16()]:code<=10000?[r.u32(),r.u32()]:[r.u32(),r.u32(),r.u32()];
};
READ.moHistoryFolder_c=(r,o)=>{
 feature(r,o);
 if(r.saveCode>=11000)o.x=r.u32();
 const n=r.count();o.items=[];
 if(n>1000)throw Error('history count out of range at '+r.p);
 for(let i=0;i<n;i++)o.items.push(r.object('history item'));
};
READ.moSelectionSetFolder_c=(r,o)=>{
 feature(r,o);
 if(r.saveCode>=11000)o.x=r.u32();
 const n=r.count();o.items=[];
 if(n>1000)throw Error('selection count out of range at '+r.p);
 for(let i=0;i<n;i++)o.items.push(r.object('selection set'));
 if(n===0)o.endWord=r.u32();
};
const bwidth=c=>c<10000?10:c===10000?12:16;
READ.moSurfaceBodyFolder_c=(r,o)=>{feature(r,o);o.x=r.bytes(bwidth(r.saveCode));};
READ.moSolidBodyFolder_c=(r,o)=>{
 feature(r,o);o.x=r.bytes(bwidth(r.saveCode));
 const w=r.b.readUInt16LE(r.p);
 if(w<0x7fff)o.body=r.object('body pointer');
};
READ.moMaterialFolder_c=(r,o)=>{
 feature(r,o);
 if(r.saveCode>=11000)o.x0=r.u32();
 o.material=r.str();
 if(r.saveCode>=6000)o.x=r.u32();
};
READ.moRefPlane_c=(r,o)=>{
 feature(r,o);
 const code=r.saveCode;
 o.x=r.bytes(code<6000?140:code===6000?142:code<13000?146:150);
 o.data=r.object('reference plane data');
};
const originalComp=READ['@comp'];
READ['@comp']=(r,o)=>{
 if(r.saveCode===undefined)return originalComp(r,o);
 const c=r.saveCode;
 o.v=r.u16();r.expect(2,o.v,'component marker');o.flags=r.u32();o.a=r.u8();o.kind=r.u32();o.kind2=r.u32();o.x0=r.bytes(28);
 const n=c<=10000?0:c===11000?24:c===12000?32:c<17000?36:40;
 o.tail=r.bytes(n);
};
READ.moHistoryFeatItemData_c=(r,o)=>{
 o.raw=r.bytes(18);
 if(r.saveCode>=10000)o.str=r.str();
 o.comp=r.objectAs('moCompFeature_c','history feature');
};
READ.moDetailCabinet_c=(r,o)=>{
 feature(r,o);const c=r.saveCode;
 const w=c<6000?18:c<=10000?20:c<13000?24:28;
 const a=r.p;
 o.a=r.u16();o.scale=[r.f64(),r.f64()];o.x=r.bytes(w-18);
};
READ.moDefaultRefPlnData_c=(r,o)=>{
 o.origin=r.vec();o.normal=r.vec();o.hasRot=r.u8();
 if(o.hasRot===1)o.rot=[r.vec(),r.vec(),r.vec()];
 else r.expect(0,o.hasRot,'plane orientation flag');
 o.v=r.vec();
 const c=r.saveCode;
 o.display=r.bytes(c<=6000?88:c<12000?90:96);
};
const oldSketch=READ.sgSketch;
READ.sgSketch=(r,o)=>{
 const current=r.sketchIndex;
 r.sketchIndex=o.index;
 try{return oldSketch(r,o);}finally{r.sketchIndex=current;}
};
const fallback={};
const dims=new Map();
for(const cls of ['moSkDimHandleValG2_c','moSkDimHandleRadial_c','moSkDimHandleCircularPattCnt_c']){
 fallback[cls]=READ[cls];
 READ[cls]=(r,o)=>{
  const code=r.saveCode,width={4700:75,7000:79,8000:79,9000:79,10000:79,11000:103,12000:111,13000:115,14000:115,15000:115,16000:115,17000:119,18000:119,19000:119}[code];
  const a=r.p;
  let pos;
  if(width && r.sketchIndex!==undefined && a+width+4<=r.b.length){
   pos=a+width-12;
   const tag=r.b.readUInt16LE(pos), good=tag===r.sketchIndex;
   const key=JSON.stringify([code,cls,good]),m=dims.get(key)??{n:0,shifts:0,marker:0,examples:[]};
   m.n++;m.shifts += [-2,2].filter(x=>pos+x>=0&&r.b.readUInt16LE(pos+x)===r.sketchIndex).length;
   m.marker+=r.b.subarray(a+width,a+width+3).equals(Buffer.from('fffeff','hex'));
   if(m.examples.length<4)m.examples.push([r.currDigest?.slice(0,8),a,pos,tag,r.sketchIndex]);
   dims.set(key,m);
   if(good&&process.env.TRYA==='1'){
    o.x0=r.bytes(width-12);
    o.sketch=r.object('dim sketch');
    return;
   }
  }
  return fallback[cls](r,o);
 };
}
for(const [k,f] of Object.entries(legacyReads)){const now=READ[k];if(f!==now)READ[k]=(r,...args)=>r.saveCode===undefined?f(r,...args):now(r,...args);}
const sha=b=>createHash('sha256').update(b).digest('hex');
const counts={}, seen=new Set();
const inc=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), d=sha(bytes);
  if(seen.has(d))continue;seen.add(d);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
  for(const s of map.streams.filter(x=>x.type==='Config-N-ResolvedFeatures')){
   const all=streams(bytes), b=Buffer.from(all[s.name]);
   const legacy=b.readUInt16LE(2)===0xffff, pre={};
   for(const [name,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
    const at=b.indexOf(name);
    if(at<0)continue;
    const code=b.readUInt16LE(at+name.length);
    if(code&0x8000)pre[code&0x7fff]=role;
   }
   let first;
   try{
    const c0=all[s.name.replace(/-ResolvedFeatures$/,'')];
    if(legacy){const start=readConfig0(Buffer.from(c0));assert(start.end);first=start.next;}
    else first=b.readUInt32LE(0);
   }catch{inc('noInitialIndex');continue;}
   const r=new Reader(b,first,pre), N=[];
   r.legacy=legacy;r.p=legacy?0:4;r.saveCode=map.version;r.currDigest=d;
   const count=r.count();
   try{
    for(let i=0;i<count;i++){
     const o=r.object('top');
     if(o&&o.class===undefined){
      throw Error('top-level reference');
     }
     N.push(o?.class??'null');
    }
    if(b.length-r.p>2)throw Error('archive bytes remain');
    inc('full');inc('full.'+map.version);
   }catch(e){
    let kind=String(e.message).split(' at ')[0].replace(/unknown class index.*/,'unknown class index');
    const last=N.at(-1)??'first';
    inc(kind+' after '+last);
   }
  }
 }
}
console.log(JSON.stringify({counts,dimEvidence:Object.fromEntries(dims)},null,2));
