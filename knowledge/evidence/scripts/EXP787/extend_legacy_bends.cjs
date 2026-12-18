'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP786/extend_legacy_sheet_template.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('sheet template continuation changed');
 source=source.replace(a,()=>b);
}
const a=source.indexOf('READ.moSMBaseFlange_c=');
const z=source.indexOf('\n`;\nsource=source.slice',a);
if(a<0||z<=a)throw Error('sheet template continuation boundary');
const tube=String.raw`READ.moSMBaseFlange_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000)throw Error('unchecked old base flange');
 oldFeature(r,o);
 const src=o.node.children[0], child=r.objects.get(src.ref);
 if(o.id!==80||child?.class!=='moProfileFeature_c'||child.id!==22||r.p!==59651)
  throw Error('legacy base flange owner');
 r.baseFlange=[o.at,r.p,o.id,child.index,child.id,o.node.children.length];
 throw Error('legacy base flange body');
};
READ.moSketchBend_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000)throw Error('unchecked code-7000 sketch bend');
 oldFeature(r,o);
 if(![92,98,110].includes(o.id))throw Error('unchecked legacy bend object');
 (r.bendStarts??=[]).push([o.at,r.p,o.id,o.node?.index]);
 const a=r.p;
 checkNoObjects(r,a,a+122);r.bytes(122);
 r.template7000=true;
 try{
  o.radius=r.object('legacy sketch bend radius');
  if(o.radius?.class!=='moDisplayRadialDim_c')throw Error('legacy sketch bend radius class');
  const a=r.p;checkNoObjects(r,a,a+35);r.bytes(35);
  o.angle=r.object('legacy sketch bend angle');
  if(o.angle?.class!=='moDisplayAngularDim_c')throw Error('legacy sketch bend angle class');
  r.bendDisplay=[o.radius.at,o.angle.at,o.radius.edge?.feature??null,o.radius.edge?.stamp??null,
                 o.angle.handle.dim.param.value??null,o.angle.arc,o.radius.handle.dim.param.end,o.angle.handle.dim.param.end,o.angle.fav.at];
  for(let i=0;i<3;i++){
   const a=r.p,x=r.object('legacy sketch bend scalar display');
   if(x?.class!=='moDisplayDim_c')throw Error('legacy bend scalar display at '+a);
   (r.bendScalars??=[]).push([x.at,x.end,x.handle.dim.class,x.handle.dim.param.value??null]);
   const w=[38,4,0][i];
   if(w){checkNoObjects(r,r.p,r.p+w);r.bytes(w);}
  }
  const poseStart=r.p;
  if(r.u32()!==0xffffffff)throw Error('legacy bend pose signed head');
  checkNoObjects(r,r.p,r.p+17);r.bytes(17);
  const pose=[];
  for(let k=0;k<2;k++){
   const a=r.p, flag=r.u8();
   if(flag>1)throw Error('legacy bend transform presence at '+a);
   const m=flag?[r.vec(),r.vec(),r.vec()]:null,t=r.vec(),s=r.f64(),tail=r.u8();
   if(s!==1||tail)throw Error('legacy bend transform tail at '+a);
   pose.push([a,r.p,m,t,s]);
  }
  checkNoObjects(r,r.p,r.p+38);r.bytes(38);
  const ownerAt=r.p, owner=r.object('legacy bend sketch owner');
  const sketch=r.objects.get(owner?.ref);
  if(sketch?.class!=='sgSketch')throw Error('legacy bend sketch context');
  const H=[];
  r.dimension7000=true;
  try{
   for(let j=0;j<3;j++){
    H.push(r.object('legacy bend sketch handle'));
    if(j===1&&o.id===110&&r.u16())throw Error('legacy arc placeholder gap');
   }
  }finally{r.dimension7000=false;}
  const kinds=H.map(h=>h?.class);
  if(o.id===110){
   if(kinds.join('/')!=='sgArcHandle/sgEntHandle/sgEntHandle'||H.slice(1).some(h=>r.b.readUInt16LE(h.at+2)!==0x777f)||r.bytes(8).some(Boolean))
    throw Error('legacy arc bend sketch handle sequence');
  }else if(H[0]?.class!=='sgPointHandle'||H.slice(1).some(x=>!['sgLineHandle','sgArcHandle'].includes(x?.class))||r.bytes(6).some(Boolean)){
   throw Error('legacy bend sketch handle sequence');
  }
  (r.bendRecords??=[]).push([o.at,r.p,o.id,poseStart,pose.map(([a,z,m,t,scale])=>[a,z,m,scale]),
    ownerAt,owner.ref,H.map(h=>[h.at,h.end,h.class,r.b.readUInt16LE(h.at+2),h.index]),r.bendDisplay]);

 }finally{r.template7000=false;}
};
const oldInt=READ.moIntegerParameter_c;
READ.moIntegerParameter_c=(r,o)=>{
 if(!r.template7000)return oldInt(r,o);
 r.parameter7000=true;
 try{oldInt(r,o);}finally{r.parameter7000=false;}
};
`;
source=source.slice(0,a)+tube+source.slice(z);
replace("'moScalerDim_c','ParallelPlaneDistanceDim_c'].includes",
        "'moScalerDim_c','ParallelPlaneDistanceDim_c','AngleDim_c','moNumberDim_c'].includes");
replace("flangeSketch:R.flangeSketch,","baseFlange:R.baseFlange,bendRecords:R.bendRecords,bendScalars:R.bendScalars,");
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
