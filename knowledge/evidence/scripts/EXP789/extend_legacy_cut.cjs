'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP788/extend_legacy_base_flange.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('legacy base flange continuation changed');
 source=source.replace(a,()=>b);
}
const first=String.raw`
const priorIceEnd=READ.moProfileFeature_c;
READ.moProfileFeature_c=(r,o)=>{
 if(r.featureArchive7000&&r.saveCode===7000&&o.at===78057)
  throw Error('legacy profile after first cut');
 return priorIceEnd(r,o);
};
const priorIceBendEnd=READ.moBendEndSurfIdRep_c;
READ.moBendEndSurfIdRep_c=(r,o)=>{
 if(!r.ice7000)return priorIceBendEnd(r,o);
 sourceOf(r,o);
 o.selectors=[r.u32(),r.u32()];
 o.child=r.object('legacy cut bend-end child');
 if(o.child!==null&&!['moThinClosingSurfIdRep_c','moUnBendSurfIdRep_c','moFromSktEntSurfIdRep_c',
                        'moFromSktEnt3IntSurfIdRep_c'].includes(o.child?.class))
  throw Error('legacy cut bend-end child class');
};
const legacyFirstIce=(()=>{
 const file=require.resolve(p.join(specific,'classes.js')), prior={...READ};
 const old=fs.readFileSync(file,'utf8'), find="o.y0=[r.u16(),r.u16()];o.bbox=r.object('bbox');";
 const a=old.indexOf('R.moExtrusion_c='),z=old.indexOf('R.moFromEndSpec_c=',a);
 const part=old.slice(a,z);
 if(a<0||z<=a||part.split(find).length!==2)throw Error('extrusion source changed');
 const source=old.slice(0,a)+part.replace(find,"o.secondary=r.object('legacy cut secondary face reference');"+find)+old.slice(z);
 require('node:vm').compileFunction(source,['require'])(require('node:module').createRequire(file));
 const f=READ.moExtrusion_c;Object.assign(READ,prior);return f;
})();
READ.moICE_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000||o.at!==75155)throw Error('unchecked old ICE class');
 r.derived7000=true;r.ice7000=true;r.template7000=true;
 try{legacyFirstIce(r,o);}
 finally{r.derived7000=false;r.ice7000=false;r.template7000=false;}
 if(o.id!==137||r.p!==78057||r.classes.get(r.b.readUInt16LE(r.p)&0x7fff)?.name!=='moProfileFeature_c')
  throw Error('legacy first ICE boundary');
 const source=r.objects.get(o.node.children[0]?.ref);
 const D=o.endSpec.dim.handle.dim.param;
 const prev=o.scope[0];
 if(source?.id!==117||o.scope.length!==1||o.spec?.class!=='moPMarkRecord_c'||
    o.secondary?.class!=='moFaceRef_c'||o.bbox.owner.ref!==o.index||
    o.groups.length!==1||o.groups[0].bbox.owner.ref!==o.index||
    o.endSpec?.dim2!==null||D?.class!=='moLengthParameter_c'||D.value!==0.01)
  throw Error('legacy first ICE operation owner '+JSON.stringify([source?.id,o.scope.length,o.spec?.class,o.secondary?.class,o.bbox.owner?.ref,o.index,o.groups.length,o.groups[0]?.bbox?.owner?.ref,o.endSpec.dim2,D?.class,D?.value]));
 r.cutProof=[o.at,r.p,o.id,o.index,source.index,source.id,prev.body.at,prev.body.end,prev.kinds,prev.x,
   o.secondary.at,o.secondary.end,o.bbox.at,o.bbox.end,o.groups[0].bbox.at,o.groups[0].bbox.end,
   o.spec.at,o.spec.end,o.endSpec.at,o.endSpec.end,D.at,D.end,D.value,o.endSpec.dim.fav.at,
   o.from.at,o.from.end];
};
`;
replace("throw Error('legacy base flange successor');","");
replace("if(!r.baseFlange7000)return oldFlangeMark(r,o);","if(!r.baseFlange7000&&!r.ice7000)return oldFlangeMark(r,o);");
replace("if(n!==1)throw Error('legacy base flange mark count');","if(n!==(r.ice7000?0:1))throw Error('legacy sheet operation mark count');");
const line=String.fromCharCode(10);
const boundary="`;"+line+"source=source.slice(0,a)+flange+source.slice(z);";
replace(boundary,first+boundary);
const compile="vm.compileFunction(source,";
const widen="replace('top.length!==16||top.at(-1)[1]!==37484','top.length!==18||top.at(-1)[1]!==78057');";
const carry="replace("+JSON.stringify(compile)+","+JSON.stringify(widen+line+compile)+");";
replace(compile,carry+line+compile);
replace('flangeGroups:R.flangeGroups,bendRecords','flangeGroups:R.flangeGroups,cutProof:R.cutProof,bendRecords');
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
