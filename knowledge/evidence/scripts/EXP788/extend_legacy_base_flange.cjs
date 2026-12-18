'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP787/extend_legacy_bends.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('bend continuation changed');
 source=source.replace(a,()=>b);
}
const a=source.indexOf('READ.moSMBaseFlange_c=',source.indexOf('const tube=String.raw'));
const z=source.indexOf('READ.moSketchBend_c=',a);
if(a<0||z<=a)throw Error('legacy base flange continuation shape');
const flange=String.raw`READ.moSMBaseFlange_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000)throw Error('unchecked old base flange');
 oldFeature(r,o);
 const source=r.objects.get(o.node.children[0]?.ref);
 if(source?.id!==22||o.id!==80||o.node.children.length!==4)throw Error('legacy flange node owner');
 r.baseFlange=[o.at,r.p,o.id,source.index,source.id,o.node.children.length];
 const a=r.p;
 if(r.b.readUInt32LE(a+24)!==101)throw Error('legacy base flange body word');
 checkNoObjects(r,a,a+66);r.bytes(66);
 r.baseFlange7000=true;
 try{o.mark=r.object('legacy base flange mark');}finally{r.baseFlange7000=false;}
 if(o.mark?.class!=='moPMarkRecord_c'||r.p!==59865)throw Error('legacy base flange mark boundary');
 r.template7000=true;
 try{o.radius=r.object('legacy base flange radius');}finally{r.template7000=false;}
 if(o.radius?.class!=='moDisplayRadialDim_c')throw Error('legacy base flange radius class');
 r.flangeProof=[o.mark.at,o.mark.end,o.mark.entries.map(x=>x[0]),o.radius.at,o.radius.end,
   o.radius.handle.dim.param.value??null,o.radius.edge?.class??null,o.radius.edge?.feature??null];
 const pre=r.p;checkNoObjects(r,pre,pre+17);r.bytes(17);
 o.scope=r.object('legacy sheet flange component');
 if(o.scope?.class!=='moCompSheetmetalFeat_c')throw Error('legacy sheet flange scope');
 const hdr=r.p;checkNoObjects(r,hdr,hdr+21);r.bytes(21);
 o.depth=r.f64();
 r.template7000=true;
 try{o.depthDisplay=r.object('legacy base flange depth display');}finally{r.template7000=false;}
 if(o.depthDisplay?.class!=='moDisplayDistanceDim_c')throw Error('legacy base flange depth display');
 r.flangeDepth=[pre,o.scope.at,o.scope.end,o.scope.atom,o.scope.bends.map(x=>[x.ref,r.objects.get(x.ref).id]),
   o.scope.profile.ref,hdr,o.depth,o.depthDisplay.at,o.depthDisplay.end,o.depthDisplay.handle.dim.param.value??null,o.depthDisplay.handle.dim.param.end,o.depthDisplay.fav.at];
 const tail=r.p;
 o.scalar=r.f64();
 const groups=[];
 r.dimension7000=true;
 try{
  for(let j=0;j<4;j++){
   const a=r.p,n=r.u32(),scope=r.object('legacy flange derivative sketch source');
   const source=r.objects.get(scope?.ref);
   if(n!==[2,1,2,2][j]||source?.class!=='sgSketch')throw Error('legacy base flange source handle list');
   const H=[];
   for(let k=0;k<n;k++)H.push(r.object('legacy flange source geometry handle'));
   if(H.some(h=>!['sgPointHandle','sgLineHandle','sgArcHandle'].includes(h?.class)))
    throw Error('legacy base flange source handle class');
   groups.push([a,r.p,scope.ref,H.map(h=>[h.at,h.end,h.class,h.id,h.index])]);
  }
 }finally{r.dimension7000=false;}
 r.flangeGroups=[tail,r.p,o.scalar,groups];
 const priorDistance=r.distance7000,priorCircle=r.circle7000;
 r.distance7000=[];r.circle7000=[];r.derived7000=true;
 try{o.derived=r.object('legacy derived flange profile');}
 finally{
  r.derivedDimensions=[r.distance7000.length,r.circle7000.length];
  r.derived7000=false;r.distance7000=priorDistance;r.circle7000=priorCircle;
 }
 if(o.derived?.class!=='moProfileFeature_c'||o.derived.id!==117||r.p!==75155)
  throw Error('legacy base flange derived profile');
 r.completeFlange=[o.at,r.p,o.id,o.index];
 throw Error('legacy base flange successor');
};
const oldFlangeMark=READ.moPMarkRecord_c;
READ.moPMarkRecord_c=(r,o)=>{
 if(!r.baseFlange7000)return oldFlangeMark(r,o);
 o.word=r.u32();o.before=r.bytes(44);
 const n=r.u32();if(n!==1)throw Error('legacy base flange mark count');
 o.entries=[];
 for(let i=0;i<n;i++){
  const k=r.u32(),a=r.p, v=r.str();
  if(k!==101||v.length!==36)throw Error('legacy base flange mark row');
  o.entries.push([k,a,r.p]);
 }
 o.after=r.bytes(14);
};
READ.moCompSheetmetalFeat_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000)throw Error('unchecked old sheetmetal component');
 o.comp=r.objectAs('@comp','legacy sheetmetal component context');
 o.atom=r.u32();o.kind=r.u32();
 if(o.comp?.class!=='moUnitComponent_c'||o.atom!==101||o.kind!==2||r.bytes(8).some(Boolean))
  throw Error('legacy sheetmetal component header');
 const n=r.u16();
 if(n!==3)throw Error('legacy sheetmetal component bend count');
 o.bends=[];
 for(let k=0;k<n;k++){
  const x=r.object('legacy sheetmetal component bend'); o.bends.push(x);
  if(r.objects.get(x?.ref)?.class!=='moSketchBend_c')throw Error('legacy component bend target');
 }
 if(r.u32()!==5)throw Error('legacy sheetmetal profile word');
 o.profile=r.object('legacy base flange source sketch');
 if(r.objects.get(o.profile?.ref)?.class!=='moProfileFeature_c')throw Error('legacy component profile target');
};
READ.moThinOffsetSurfIdRep_c=(r,o)=>{
 if(!r.derived7000)throw Error('unchecked legacy thin offset');
 sourceOf(r,o);
 o.selector=r.u32();
 o.child=r.object('legacy thin offset child');
 if(o.child?.class!=='moBendEndSurfIdRep_c')throw Error('legacy thin offset child');
};
const derivedThinClosing=READ.moThinClosingSurfIdRep_c;
READ.moThinClosingSurfIdRep_c=(r,o)=>{
 if(!r.derived7000)return derivedThinClosing(r,o);
 sourceOf(r,o);
 o.tag=[r.u32(),r.u32()];
 o.child=r.object('legacy derived thin closing child');
 if(o.child!==null)throw Error('legacy derived thin closing child');
};

const oldDerivedBendEnd=READ.moBendEndSurfIdRep_c;
READ.moBendEndSurfIdRep_c=(r,o)=>{
 if(!r.derived7000)return oldDerivedBendEnd(r,o);
 sourceOf(r,o);
 o.selectors=[r.u32(),r.u32()];
 o.child=r.object('legacy derived bend-end child');
 if(o.child!==null&&o.child?.class!=='moThinClosingSurfIdRep_c')
  throw Error('legacy derived bend-end child');
};
const oldDerivedEdgeRef=READ.moEdgeRef_c;
READ.moEdgeRef_c=(r,o)=>{
 oldDerivedEdgeRef(r,o);
 if(!r.derived7000||o.rep?.class!=='moFromSktEntSurfIdRep_c')return;
 const a=o.rep.end, tag=r.b.readUInt16LE(a);
 if(r.p!==a+2||r.classes.get(tag&0x7fff)?.name!=='moUnBendSurfIdRep_c')
  throw Error('legacy derivative edge second name');
 r.p=a;
 o.secondName=r.object('legacy derived edge second name');
 if(o.secondName?.class!=='moUnBendSurfIdRep_c')throw Error('legacy derived edge second name class');
};
const oldDerivedCompEdge=READ.moCompEdge_c;
READ.moCompEdge_c=(r,o)=>{
 if(!r.derived7000)return oldDerivedCompEdge(r,o);
 o.comp=r.objectAs('@comp','derived edge comp');o.a=r.u8();
 o.edge=r.object('derived edge ref');
 const w=o.edge?.secondName?40:62;
 checkNoObjects(r,r.p,r.p+w);o.x0=r.bytes(w);
};
const priorLegacyExt=READ.moSketchExtRef_w;
READ.moSketchExtRef_w=(r,o)=>{
 if(!r.derived7000)return priorLegacyExt(r,o);
 o.ent=r.object('legacy derived edge reference');
 const point=o.ent?.class==='moCompSketchEntHandle_c'&&o.ent.feature===5&&o.ent.handle?.id===0;
 if(!point){
  if(o.ent?.class!=='moCompEdge_c')throw Error('legacy derived external edge class');
  const q=r.p,w=o.ent.edge?.rep?.class==='moEndFaceSurfIdRep_c'?2:28;
  checkNoObjects(r,q,q+w);r.bytes(w);
 }
 const a=r.p,tail=r.bytes(48);
 if(tail.readInt32LE(22)!==-12345||tail.readInt32LE(26)!==-12345||
    tail.readUInt32LE(30)||tail.readUInt32LE(34)!==7000)
  throw Error('legacy derived external edge trailer');
 const z=r.p;
 if(!r.b.subarray(z,z+3).equals(Buffer.from('fffeff','hex')))throw Error('legacy derived edge CString');
 const name=r.str();
 if(point){
  if(!name.startsWith('Point1@'))throw Error('legacy derived origin name');
  return;
 }
 const rep=o.ent.edge.rep, chain=[];
 for(let o=rep;o;o=o.child)chain.push([o.class,o.fr?.feature??o.link?.feature??null,o.entity??null]);
 const second=o.ent.edge.secondName;
 const other=second?[second.at,second.end,second.index,second.link.feature,second.link.index]:null;
 (r.derivedRefs??=[]).push([o.at,o.ent.at,o.ent.end,a,z,r.p,o.ent.edge.tag,name.length,chain,other]);
};
const priorOrdinary=READ.moProfileFeature_c;
READ.moProfileFeature_c=(r,o)=>{
 if(!r.derived7000)return priorOrdinary(r,o);
 priorOrdinary(r,o);
 const S=o.sketch,z=S.end+20;
 if(r.p!==z+2||o.t2!=='00000000ffff'||!r.b.subarray(z,z+decl('moICE_c').length).equals(decl('moICE_c')))
  throw Error('legacy derivative sketch boundary at '+r.p);
 r.p=z;
 r.derivedProof=[o.at,r.p,o.id,S.at,S.end,S.index,S.plane.at,S.plane.end,S.plane.feature,
   S.rot,S.chains.map(c=>[c.at,c.end,c.ents]),S.axis?.id??null,S.list1?.items.length??null];
};
{
 const path=require.resolve(p.join(specific,'classes.js')), prior={...READ};
 const from=fs.readFileSync(path,'utf8'), set=[
  ["p.h=[r.object('point handle 1'),r.object('point handle 2')];",
   "r.point7000=true;try{p.h=[r.object('point handle 1'),r.object('point handle 2')];}finally{r.point7000=false;}"],
  ["q.h.push(r.object('relation entity'))",
   "{r.relation7000=true;try{q.h.push(r.object('relation entity'));}finally{r.relation7000=false;}}"],
  ['r.legacy?10:30','r.legacy?19:30'],
  ["o.axis=r.object('sketch axis');","r.axis7000=true;try{o.axis=r.object('sketch axis');}finally{r.axis7000=false;}"]
 ];
 let body=from;
 for(const [a,z] of set){
  if(body.split(a).length!==2)throw Error('legacy derived sketch source changed');
  body=body.replace(a,()=>z);
 }
 require('node:vm').compileFunction(body,['require'])(require('node:module').createRequire(path));
 const derived=READ.sgSketch;
 Object.assign(READ,prior);
 READ.sgSketch=(r,o)=>r.derived7000?derived(r,o):prior.sgSketch(r,o);
 const axis=READ.sgLineHandle;
 READ.sgLineHandle=(r,o)=>{
  axis(r,o);
  if(r.axis7000)o.flags7000=r.u32();
 };
}
`;
source=source.slice(0,a)+flange+source.slice(z);
replace("baseFlange:R.baseFlange,bendRecords","baseFlange:R.baseFlange,completeFlange:R.completeFlange,"+
        "derivedProof:R.derivedProof,derivedDimensions:R.derivedDimensions,derivedRefs:R.derivedRefs,flangeProof:R.flangeProof,flangeDepth:R.flangeDepth,"+
        "flangeGroups:R.flangeGroups,bendRecords");
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
