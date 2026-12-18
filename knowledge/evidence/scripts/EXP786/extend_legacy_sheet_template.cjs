'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP785/extend_legacy_sketch.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('legacy sketch continuation changed');
 source=source.replace(a,()=>b);
}
const start=source.indexOf('READ.moTemplateSheetMetal_c=');
const end=source.indexOf('\n`;\nreplace',start);
if(start<0||end<=start)throw Error('legacy sketch continuation boundary');
const template=String.raw`const templateHandle=READ.moFeatureDimHandle_c;
READ.moFeatureDimHandle_c=(r,o)=>{
 if(!r.template7000)return templateHandle(r,o);
 o.x0=r.bytes(67);
 o.dim=r.object('legacy sheet template dimension');
 if(!['ThreeDRadiusDim_c','moScalerDim_c','ParallelPlaneDistanceDim_c'].includes(o.dim?.class))throw Error('legacy sheet template dimension class');
 const field=o.dim.param,ref=r.objects.get(field.ref);
 if(!field?.class&&ref?.class!=='moLengthParameter_c')throw Error('legacy preloaded dimension class');
 (r.templateFields??=[]).push([o.at,o.dim.at,o.dim.class,field.at??null,field.end??null,field.value??null,
   field.ref??null,ref?.class??null,field.node?.name??null,ref?.value??null,
   ref?.node?.name==='Epaisseur',ref?.at??null,ref?.end??null]);
};
READ.moScalerDim_c=READ.ParallelPlaneDistanceDim_c;
READ.moScalerParameter_c=READ.moLengthParameter_c;
const preloadedLength=READ.moLengthParameter_c;
READ.moLengthParameter_c=(r,o)=>{
 if(r.saveCode!==7000||r.featureArchive7000||![24923,24993].includes(o.at))return preloadedLength(r,o);
 o.node=r.object('legacy preloaded thickness name');
 if(o.node?.class!=='moNodeName_c'||o.node?.name!=='Epaisseur'||r.u32())
  throw Error('legacy preloaded thickness field');
 o.value=r.f64();
 r.styleTail7000=1;
};
READ.moTemplateSheetMetal_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked template sheet metal class');
 oldFeature(r,o);
 r.sheetStart=[o.at,r.p,o.id];
 const x=r.p;
 if(r.classes.get(r.b.readUInt16LE(x+122)&0x7fff)?.name!=='moDisplayRadialDim_c')
  throw Error('legacy template display radial tag');
 checkNoObjects(r,x,x+122);r.bytes(122);
 r.template7000=true;
 try{
  o.display=r.object('legacy sheet template display radius');
  if(o.display?.class!=='moDisplayRadialDim_c')throw Error('legacy template radius display');
  const h=r.p;
  if(r.u32()!==1||r.bytes(9).some(Boolean))throw Error('legacy sheet bend table prelude');
  const z=r.p, table=r.str();
  const n=r.p;
  if(r.u32()!==1||r.u8()!==1)throw Error('legacy sheet bend table footer');
  r.templateTable=[h,z,n,r.p,table.toLowerCase().endsWith('.xls')];
  o.factor=r.object('legacy sheet template factor display');
  if(o.factor?.class!=='moDisplayDim_c')throw Error('legacy sheet template factor display');
  if(r.u32()!==0xffffffff)throw Error('legacy sheet factor footer');
  o.scalarDisplay=r.object('legacy sheet template scalar display');
  if(o.scalarDisplay?.class!=='moDisplayDistanceDim_c')throw Error('legacy sheet template scalar display');
  checkNoObjects(r,r.p,r.p+68);r.bytes(68);
  o.depth=r.object('legacy sheet template thickness bound');
  if(o.depth?.class!=='moDisplayDistanceDim_c')throw Error('legacy sheet template thickness child');
  if(r.u32()!==1)throw Error('legacy sheet thickness bound footer');
  o.relief=r.object('legacy sheet template trailing display');
  if(o.relief?.class!=='moDisplayDim_c')throw Error('legacy sheet template trailing display');
  const end=r.p;checkNoObjects(r,end,end+42);r.bytes(42);
  if(!r.b.subarray(r.p,r.p+decl('moSMBaseFlange_c').length).equals(decl('moSMBaseFlange_c')))
   throw Error('legacy sheet template successor');
  r.templateEnd=[end,r.p,o.id];
  r.templateDisplays=[o.display,o.factor,o.scalarDisplay,o.depth,o.relief].map(q=>[
    q.class,q.at,q.end,q.handle.at,q.fav.at,q.views.length]);
 }finally{r.template7000=false;}
};
READ.moSMBaseFlange_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000)throw Error('unchecked old base flange');
 try{oldFeature(r,o);}
 catch(error){
  const node=[...r.objects.values()].find(x=>x.at===o.at+22&&x.class==='moNodeName_c');
  const child=r.objects.get(node?.children?.[0]?.ref);
  if(node?.id!==80||child?.class!=='moProfileFeature_c'||child.id!==22||
     r.b.readUInt16LE(37574)!==child.index)throw error;
  r.flangeSketch=[o.at,node.at,node.id,37574,child.index,child.id];
  throw error;
 }
 throw Error('legacy base flange continuation');
};
`;
source=source.slice(0,start)+template+source.slice(end);
replace("'moDisplayAngularDim_c'].map","'moDisplayAngularDim_c','moDisplayDim_c'].map");
replace("top.length!==15||top.at(-1)[1]!==30105","top.length!==16||top.at(-1)[1]!==37484");
replace("sheetStart:R.sheetStart,","sheetStart:R.sheetStart,templateFields:R.templateFields,"+
        "templateDisplays:R.templateDisplays,flangeSketch:R.flangeSketch,templateEnd:R.templateEnd,templateTable:R.templateTable,");
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
