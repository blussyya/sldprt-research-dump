'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP784/extend_legacy_origin.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('Origin continuation changed');
 source=source.replace(a,()=>b);
}
const wider=String.raw`.replace("q.h.push(r.object('relation entity'))",
    "{r.relation7000=true;try{q.h.push(r.object('relation entity'));}finally{r.relation7000=false;}}")
   .replace("o.x6=r.bytes(28).toString('hex');", "o.x6=r.bytes(r.archivedSketchFoot7000?9:28).toString('hex');")
   .replace("o.regions=r.objectAs('@oblist','sketch regions');o.x6b=r.bytes(r.origin7000?24:r.legacy?10:30).toString('hex');",
      "if(r.archivedSketchFoot7000){const n=r.u32();if(n!==2)throw Error('legacy extension indicators count '+n);o.indicators=[];for(let k=0;k<n;k++)o.indicators.push(r.object('extension line indicator'));o.x6b=r.bytes(36);if(o.x6b.some(Boolean))throw Error('legacy indicator trailer');}else{o.regions=r.objectAs('@oblist','sketch regions');o.x6b=r.bytes(r.origin7000?24:r.legacy?10:30).toString('hex');}")
   .replace("o.x4=r.bytes(r.legacy?8:12)","o.x4=r.bytes(r.origin7000?2:r.legacy?8:12)")`;
replace(`.replace("o.x4=r.bytes(r.legacy?8:12)","o.x4=r.bytes(r.origin7000?2:r.legacy?8:12)")`,wider);
replace('r.point7000||r.dimension7000','r.point7000||r.dimension7000||r.relation7000');
const after=String.raw`{
 const file=require.resolve(p.join(specific,'classes.js')), prior={...READ};
 const body=fs.readFileSync(file,'utf8').replace('r.legacy?374-159:556-159','r.legacy?(r.display7000?396:374)-159:556-159').replace('r.legacy?(x2011||248):374','r.legacy?(r.display7000?(x2011||248)+66:(x2011||248)):374');
 require('node:vm').compileFunction(body,['require'])(require('node:module').createRequire(file));
 const handlers=Object.fromEntries(['moDisplayDistanceDim_c','moDisplayRadialDim_c','moDisplayAngularDim_c'].map(k=>[k,READ[k]]));
 Object.assign(READ,prior);
 for(const [name,fn] of Object.entries(handlers)){
  const prev=READ[name];
  READ[name]=(r,o)=>{
   if(r.saveCode!==7000||!r.featureArchive7000)return prev(r,o);
   r.display7000=true;try{fn(r,o);}finally{r.display7000=false;}
  };
 }
}
READ.moExtensionLineIndicator_c=(r,o)=>{
 o.target=r.object('extension line target');o.flag=r.u16();
 if(!o.target?.ref||o.flag>1)throw Error('legacy indicator fields');
 (r.indicators7000??=[]).push([o.at,r.p,o.index,o.target.ref,r.objects.get(o.target.ref)?.class??null,o.flag]);
};
const oldOrdinary=READ.moProfileFeature_c;
READ.moProfileFeature_c=(r,o)=>{
 if(!r.featureArchive7000||r.saveCode!==7000||o.at!==9992)return oldOrdinary(r,o);
 r.archivedSketchFoot7000=true;
 try{
  oldOrdinary(r,o);
  const z=o.sketch.end+20;
  if(r.p!==z+2||o.t2!=='00000000ffff'||!r.b.subarray(z,z+decl('moTemplateSheetMetal_c').length).equals(decl('moTemplateSheetMetal_c')))
   throw Error('legacy ordinary sketch boundary');
  r.p=z;
  const S=o.sketch;
  r.sketch7000=[o.at,r.p,o.id,S.at,S.end,S.index,S.plane.at,S.plane.end,S.plane.feature,
    S.hasRot,S.rot,S.scale,S.rel1.map(e=>[e.type,...e.h.map(h=>[h.class,h.id,h.index])]),
    S.rel2.map(e=>[e.type,...e.h.map(h=>[h.class,h.id,h.index])]),
    S.chains.map(c=>[c.at,c.end,c.ents]),S.list1.items.map(v=>[v.class,v.at,v.end,v.handle?.at,v.fav?.at]),
    [S.lines.items,S.arcs.items].flat().map(l=>[l.p,l.id,l.s,l.e,l.centre??null])];
 }
 finally{r.archivedSketchFoot7000=false;}
};
READ.moTemplateSheetMetal_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked template sheet metal class');
 oldFeature(r,o);
 r.sheetStart=[o.at,r.p,o.id];
 throw Error('legacy sheet metal template body');
};
`;
replace("\n`;\nreplace('const seen=new Set();',","\n"+after+"\n`;\nreplace('const seen=new Set();',");
replace("top.length!==14||top.at(-1)[1]!==9992","top.length!==15||top.at(-1)[1]!==30105");
replace("stop:R.legacyStop,","stop:R.legacyStop,firstSketch:R.sketch7000,indicators:R.indicators7000,sheetStart:R.sheetStart,");
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
