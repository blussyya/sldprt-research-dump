'use strict';
// EXP-577. Walk the leading archive of downstream surface representations.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const {Reader,READ}=require('../EXP079/archive');
require('../EXP079/classes');
const P=require(p.join(p.resolve(process.argv[2]),'src/parasolid/partition'));
const known=new Set(['6ccc1814','a0ab30c8','1e794aad','3e41786b','691c128c','0e58185e','6662835c']);
const wrappers=new Set(['moBendModifiedSurfIdRep_c','moLPatternSurfIdRep_c','moMirPatternSurfIdRep_c']);
const seen=new Set();
const decl=k=>Buffer.concat([Buffer.from([255,255,1,0,k.length,0]),Buffer.from(k)]);
const component=decl('moCompFace_c');
const data=[];

function field(r,a,z,k){
  if(z>a)r.fields.push([a,z,k]);
}
function words(r,n,k){
  const a=r.p, x=Array.from({length:n},()=>r.u32());
  field(r,a,r.p,k);return x;
}
function text(r,k){
  const a=r.p,x=r.str();
  field(r,a,r.p,k);return x;
}
class Archive extends Reader {
  constructor(b,variant){
    super(b,1);
    this.p=36;
    this.fields=[];
    this.variant=variant;
    this.unresolvedInternal=0;
    this.knownReferences=[];
    this.pathChecks=[];
    this.boundaryChildAbsent=0;
  }
  object(where){
    const a=this.p,tag=this.b.readUInt16LE(a);
    const body=tag===65535?a+6+this.b.readUInt16LE(a+4):a+(tag===32767?6:2);
    const obj=super.object(where);
    field(this,a,body,tag===65535?'classDeclaration':obj?.class?'shortClassTag':tag===0?'nullReference':'objectReference');
    if(obj?.ref!==undefined&&!this.objects.has(obj.ref))this.unresolvedInternal++;
    return obj;
  }
}
READ.moCStringHandle_c=(r,o)=>{o.s=text(r,'documentHandleString');};
READ.moExtObject_c=(r,o)=>{
  const path=r.object('document path'), name=r.object('document name');
  const get=o=>o?.ref===undefined?o:r.objects.get(o.ref);
  const a=r.p;
  r.u8();r.u16();r.u32();
  field(r,a,r.p,'documentHeaderUnknown');
  for(let j=0;j<3;j++)text(r,'documentInlineString');
  const x=r.p;r.bytes(18);field(r,x,r.p,'documentFieldsUnknown');
  text(r,'documentConfiguration');
  const z=r.p;r.bytes(12+r.variant);field(r,z,r.p,'documentTailUnknown');
  const left=get(path)?.s,right=get(name)?.s;
  if(typeof left==='string'&&typeof right==='string'){
    const stem=v=>v.split(/[\\/]/).at(-1).toLowerCase().replace(/\.sldprt$/,'');
    r.pathChecks.push([left.toLowerCase().endsWith('.sldprt'),stem(left)===stem(right)]);
  }
};
READ.moFR_c=(r,o)=>{
  o.ext=r.objectAs('moExtObject_c','feature document');
  const a=r.p,id=r.u32(),sec=r.u32();
  r.knownReferences.push([a,id,sec]);
};
function name(r,o,pre,child,post){
  o.ctx=r.object('surface context');o.fr=r.object('surface feature reference');
  if(!o.fr||((o.fr.ref===undefined?o.fr:r.objects.get(o.fr.ref))?.class!=='moFR_c'))throw Error('surface feature reference');
  if(pre)words(r,pre,'surfaceSelectorUnknown');
  if(child)o.child=r.object('surface child');
  if(post)words(r,post,'surfaceSelectorUnknown');
}
READ.moWzdHoleSurfIdRep_c=(r,o)=>name(r,o,2,false,0);
READ.moLPatternSurfIdRep_c=(r,o)=>name(r,o,0,true,1);
READ.moMirPatternSurfIdRep_c=(r,o)=>name(r,o,0,true,0);
READ.moBendModifiedSurfIdRep_c=(r,o)=>name(r,o,0,true,0);
READ.moUnBendSurfIdRep_c=(r,o)=>name(r,o,1,false,0);
READ.moFromSktEnt3IntSurfIdRep_c=(r,o)=>{
  name(r,o,3,false,0);
  if(r.p===r.b.length)r.boundaryChildAbsent++;
  else o.child=r.object('surface child');
};

function run(b,stop,variant,counts,checked,shift){
  const r=new Archive(b.subarray(0,stop),variant);
  r.p+=shift;
  let err='';
  let outer=0;
  try{
    while(r.p<stop&&outer<=counts+8){
      const obj=r.object('outer surface representation');
      if(obj?.ref!==undefined&&!r.objects.has(obj.ref))throw Error('outer reference');
      outer++;
    }
  }catch(e){err=String(e).replace(/ at [0-9]+.*$/,'');}
  const complete=[...r.objects.values()].filter(x=>x.end&&x.class.includes('SurfIdRep'));
  const tally={};
  for(const x of complete)tally[x.class]=(tally[x.class]??0)+1;
  const exact=r.knownReferences.map(([p,id,sec])=>[p,checked.has((BigInt(sec)<<32n)+BigInt(id))]);
  for(const [a,hit] of exact){
    field(r,a,a+4,hit?'sameLinkFeatureId':'featureLinkIdUnknown');
    field(r,a+4,a+8,hit?'sameLinkCreationSecond':'featureLinkSecondUnknown');
  }
  return {
    variant,shift,at:r.p,full:!err&&r.p===stop,error:err,outer,classes:tally,
    surfaceObjects:complete.length,baseObjects:complete.filter(x=>!wrappers.has(x.class)).length,
    featureLinks:exact.length,matchedLinks:exact.filter(x=>x[1]).length,firstLinkMatches:exact[0]?.[1]??false,
    unresolvedInternal:r.unresolvedInternal,boundaryChildAbsent:r.boundaryChildAbsent,
    pathComparisons:r.pathChecks.length,pathSuffixes:r.pathChecks.filter(x=>x[0]).length,
    matchingStem:r.pathChecks.filter(x=>x[1]).length,
    fields:r.fields
  };
}
function read(b,d,a){
  const stop=b.indexOf(component)-4;
  if(stop<=36)return;
  const count=b.readUInt32LE(32);
  const trusted=new Set();
  for(let j=36;j+12<=stop;j++)if(b.readUInt32LE(j)===0x00068003)trusted.add(b.readBigUInt64LE(j+4));
  const tries=[-4,0,4,8].map(v=>run(b,stop,v,count,trusted,0));
  const ranked=tries.filter(x=>x.full&&x.baseObjects===count).sort((x,y)=>
    y.matchedLinks-x.matchedLinks||Number(y.firstLinkMatches)-Number(x.firstLinkMatches)||
    x.unresolvedInternal-y.unresolvedInternal);
  const best=ranked[0];
  const selected=best&&(ranked.length===1||[
    best.matchedLinks,Number(best.firstLinkMatches),best.unresolvedInternal
  ].join('/')!==[
    ranked[1].matchedLinks,Number(ranked[1].firstLinkMatches),ranked[1].unresolvedInternal
  ].join('/'))?best:null;
  const fields=[];
  const controls={};
  if(selected){
    const cover=selected.fields.slice().sort((x,y)=>x[0]-y[0]||x[1]-y[1]);
    let p=36;
    for(const [x,y,k] of cover){
      if(x<p||y>stop)throw Error('field overlap at '+x);
      if(p<x)fields.push([p,x,'surfaceBodyUnknown']);
      fields.push([x,y,k]);p=y;
    }
    if(p<stop)fields.push([p,stop,'surfaceBodyUnknown']);
    for(const shift of [-2,2])controls[shift]={closed:run(b,stop,selected.variant,count,trusted,shift).full,firstIsDeclaration:b.readUInt16LE(36+shift)===65535};
  }
  data.push({digest:d,stream:a,length:b.length,streamSHA256:crypto.createHash('sha256').update(b).digest('hex'),stop,count,selected:selected?.variant??null,
    tries:tries.map(({fields,...t})=>t),shiftControls:controls,fields});
}
for(const base of process.argv.slice(3)){
  for(const rel of fs.readdirSync(base,{recursive:true})){
    if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
    const x=fs.readFileSync(p.join(base,rel)),d=crypto.createHash('sha256').update(x).digest('hex').slice(0,8);
    if(!known.has(d)||seen.has(d))continue;seen.add(d);
    for(const [a,b] of Object.entries(P.streams(x)))if(a.endsWith('-DownstreamIdData'))read(Buffer.from(b),d,a);
  }
}
data.sort((a,b)=>a.digest.localeCompare(b.digest)||a.stream.localeCompare(b.stream));
console.log(JSON.stringify(data));
