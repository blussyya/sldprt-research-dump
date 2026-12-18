'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP783/extend_legacy_cut_list.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('cut-list continuation changed');
 source=source.replace(a,()=>b);
}
const append=String.raw`
const originalLegacyNode=READ['@node'];
READ['@node']=(r,o,inline)=>{
 if(!r.parameter7000||inline)return originalLegacyNode(r,o,inline);
 o.name=r.str();o.a=r.u32();o.flags=r.u32();o.id=r.u32();
 if(o.id!==0xffffffff)throw Error('legacy dimension parameter node');
 o.d=r.u16();
 if(r.u32())throw Error('legacy parameter spacer');
};const previousLegacyMaterial=READ.moMaterialFolder_c;
READ.moMaterialFolder_c=(r,o)=>{
 previousLegacyMaterial(r,o);
 if(r.saveCode!==7000||!r.featureArchive7000)return;
 o.tail=r.u32();
 if(!r.b.subarray(r.p,r.p+18).equals(decl('moRefPlane_c')))throw Error('legacy material folder continuation');
};

const previousLegacyPlane=READ.moRefPlane_c;
READ.moRefPlane_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return previousLegacyPlane(r,o);
 oldFeature(r,o);
 const p=r.p;
 checkNoObjects(r,p,p+146);
 r.bytes(146);
 const at=r.p;
 o.data=r.object('legacy reference plane data');
 if(o.data?.class!=='moDefaultRefPlnData_c')throw Error('old reference plane data at '+at);
 if(r.u16())throw Error('legacy reference plane nonzero end word');
 const tag=r.b.readUInt16LE(r.p);
 if(r.classes.get(tag&0x7fff)?.name!=='moRefPlane_c'&&
    !r.b.subarray(r.p,r.p+decl('moOriginProfileFeature_c').length).equals(decl('moOriginProfileFeature_c')))
  throw Error('legacy reference plane next class at '+r.p);
 r.planes??=[];
 r.planes.push([o.at,o.id,p,at,o.data.end,o.data.index,o.data.origin,o.data.normal,o.data.hasRot,o.data.rot??null]);
};

{
 const loaded=require.resolve(p.join(specific,'classes.js'));
 const source=fs.readFileSync(loaded,'utf8');
 const t='o.x6b=r.bytes(r.legacy?10:30)';
 if(source.split(t).length!==2)throw Error('sketch region footer reader changed');
 const previous={...READ};
 require('node:vm').compileFunction(source.replace(t,'o.x6b=r.bytes(r.origin7000?24:r.legacy?10:30)').replace(
     "p.h=[r.object('point handle 1'),r.object('point handle 2')];",
    "r.point7000=true;try{p.h=[r.object('point handle 1'),r.object('point handle 2')];}finally{r.point7000=false;}")
   .replace("o.list1=r.objectAs('@oblist','sketch list 1');","if(r.origin7000&&r.u32())throw Error('legacy origin auxiliary lead');o.list1=r.objectAs('@oblist','sketch list 1');")
   .replace("o.x4=r.bytes(r.legacy?8:12)","o.x4=r.bytes(r.origin7000?2:r.legacy?8:12)"),['require'])
  (require('node:module').createRequire(loaded));
 const newSketch=READ.sgSketch;
 Object.assign(READ,previous);
 READ.sgSketch=newSketch;
}

for(const name of ['sgPointHandle','sgLineHandle','sgArcHandle']){
 const original=READ[name];
 READ[name]=(r,o)=>{
  original(r,o);
  if(r.saveCode===7000&&r.featureArchive7000&&(r.point7000||r.dimension7000)&&!r.origin7000)o.flags7000=r.u32();
 };
}
const readOrigin=READ.moOriginProfileFeature_c;
READ.moOriginProfileFeature_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return readOrigin(r,o);
 r.origin7000=true;
 try{readOrigin(r,o);}finally{r.origin7000=false;}
 if(o.sketch?.class!=='sgSketch'||o.sketch.points.length!==1||o.sketch.plane?.feature!==2)
  throw Error('legacy origin sketch data');
 const S=o.sketch;
 if(S.list1?.class!=='suObList'||S.list1.items.length)throw Error('legacy origin auxiliary list');
 r.originList=[S.list1.at,S.list1.end,S.list1.index];
 r.originProof=[o.at,r.p,o.id,S.at,S.end,S.points[0].id,S.points[0].x,S.points[0].y,
                S.plane.at,S.plane.end,S.plane.feature,S.pl,S.scale,S.hasRot,o.t,o.t1,o.objs?.length,o.edges?.length];
};

const oldSketchExt7000=READ.moSketchExtRef_w;
READ.moSketchExtRef_w=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return oldSketchExt7000(r,o);
 o.ent=r.object('legacy origin point reference');
 if(o.ent?.class!=='moCompSketchEntHandle_c'||o.ent.feature!==5||o.ent.handle?.id!==0)
  throw Error('unchecked old external point reference');
 const a=r.p,tail=r.bytes(48);
 if(tail.readInt32LE(22)!==-12345||tail.readInt32LE(26)!==-12345||
    tail.readUInt32LE(30)||tail.readUInt32LE(34)!==7000)
  throw Error('old external point trailer at '+a);
 const p=r.p;
 if(!r.b.subarray(p,p+3).equals(Buffer.from('fffeff','hex')))throw Error('old external point CString');
 o.name=r.str();
 if(!o.name.startsWith('Point1@'))throw Error('old external point slot name');
 const comp=o.ent.comp;
 if(comp?.class!=='moUnitComponent_c')throw Error('legacy external component class');
 r.ext7000=[o.at,a,p,r.p,o.ent.feature,o.ent.handle.id,comp.at,
            Buffer.from(comp.x0,'hex').readUInt32LE(0)];
};

for(const name of ['moLengthParameter_c','moAngleParameter_c']){
 const orig=READ[name];
 READ[name]=(r,o)=>{
  if(r.saveCode!==7000||!r.featureArchive7000)return orig(r,o);
  r.parameter7000=true;
  try{orig(r,o);}finally{r.parameter7000=false;}
  if(!Number.isFinite(o.value)||o.value<0)throw Error('invalid legacy dimension scalar at '+o.at);
 };
}
const stdCircleDim=READ.sgCircleDim;
READ.sgCircleDim=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return stdCircleDim(r,o);
 if(r.u32())throw Error('legacy diameter head');
 o.param=r.object('legacy diameter length');
 if(o.param?.class!=='moLengthParameter_c'||r.bytes(3).some(Boolean))throw Error('legacy diameter parameter');
 o.id=r.u32();
 o.opaque=r.bytes(14);
 const type=r.u32(),n=r.u16(), flag=r.u16(),z=r.u16(),word=r.u32();
 if(![3,15].includes(type)||![2,3].includes(n)||flag>1||z)throw Error('legacy diameter selector at '+r.p);
 r.dimension7000=true;
 let A,B;
 try{A=r.object('legacy diameter arc');B=r.object('legacy diameter placeholder');}
 finally{r.dimension7000=false;}
 const a=A?.ref?r.objects.get(A.ref):A,b=B?.ref?r.objects.get(B.ref):B;
 if(a?.class!=='sgArcHandle'||b?.class!=='sgEntHandle')throw Error('legacy diameter handle classes at '+r.p);
 const tail=r.p;r.bytes(34);
 r.circle7000??=[];
 r.circle7000.push([o.at,r.p,o.param.at,o.param.end-8,o.param.value,a.id,a.index,b.index,tail,type,n,flag,word]);
};

for(const name of ['sgPntPntDist','sgPntLineDist','sgPntPntHorDist','sgPntPntVertDist','sgLLDist','sgAnglDim']){
 const original=READ[name];
 READ[name]=(r,o)=>{
  if(r.saveCode!==7000||!r.featureArchive7000)return original?.(r,o);
  if(r.u32())throw Error('legacy distance head');
  o.param=r.object('legacy distance value');
  if(o.param?.class!==(name==='sgAnglDim'?'moAngleParameter_c':'moLengthParameter_c')||r.bytes(3).some(Boolean))throw Error('legacy distance parameter');
  o.id=r.u32();o.opaque=r.bytes(14);
  const type=r.u32(),n=r.u16(), flag=r.u16(),z=r.u16(),word=r.u32();
  if(type>20||![2,3].includes(n)||flag>1||z)throw Error('legacy distance selector '+[type,n,flag,z,word].join('/')+' at '+r.p);
  const H=[];
  r.dimension7000=true;
  try{for(let j=0;j<2;j++){const o=r.object('legacy distance handle');H.push(o?.ref?r.objects.get(o.ref):o);}}
  finally{r.dimension7000=false;}
  if(H.some(x=>!['sgPointHandle','sgLineHandle','sgEntHandle','sgArcHandle'].includes(x?.class)))
   throw Error('legacy distance handle classes at '+r.p);
  const tail=r.p;r.bytes(10);
  r.distance7000??=[];
  r.distance7000.push([o.at,r.p,o.param.at,o.param.end-8,o.param.value,H.map(h=>[h.class,h.id,h.index]),tail,type,n,flag,word,name]);
 };
}
`;
replace('const seen=new Set();',append+'\nconst seen=new Set();');
replace('"for(let i=0;i<8;i++){\\n    const at=R.p;"','"for(let i=0;i<count;i++){\\n    const at=R.p;"');
replace('"throw e;");','"R.legacyStop=[i,at,R.p,R.next,e.message];break;");');
replace("if(top.length!==8||R.p!==7128||!R.b.subarray(R.p,R.p+19).equals(decl('moEqnFolder_c')))throw Error('legacy cut-list and solid-body end');",
        "if(top.length!==14||top.at(-1)[1]!==9992||R.distance7000?.length!==35||R.circle7000?.length!==8)throw Error('legacy origin and sketch prefix '+JSON.stringify(R.legacyStop));");
replace('cutList:R.cutListProof,bodyFolderSuffix:R.bodyFolderSuffix,',
        'cutList:R.cutListProof,bodyFolderSuffix:R.bodyFolderSuffix,planes:R.planes,origin:R.originProof,'+
        'originList:R.originList,oldExternal:R.ext7000,oldCircle:R.circle7000,oldDistance:R.distance7000,stop:R.legacyStop,');
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
