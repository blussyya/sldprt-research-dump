'use strict';
const fs=require('node:fs'),p=require('node:path');
const {createRequire}=require('node:module');
const vm=require('node:vm');

const input=p.resolve(process.argv.pop());
process.env.CONTEXT_INPUT=input;
process.env.REPLAY_CODE='10000';
const code=10000;
const path=require.resolve('../EXP756/replay_legacy_document_objects.cjs');
let src=fs.readFileSync(path,'utf8').replaceAll('9000','10000');
src=src.replace('o.inline=r.saveCode===10000?[wide()]:[wide(),wide()];','o.inline=[wide(),wide()];');
src=src.replace('o.tail=r.u32();\n};\nconst oldPart','o.tail=r.u32();if(r.u32())throw Error(\"nonzero code-10000 part node word\");\n};\nconst oldPart');
src=src.replace("if(o.fields[2]!==-1)throw Error('density node id');\n o.value=r.f64();",
 "if(o.fields[2]!==-1)throw Error('density node id');\n o.unassigned=r.u32();\n o.value=r.f64();");

function patch(old,text){
 if(src.split(old).length!==2)throw Error('archive reader changed at '+old);
 src=src.replace(old,()=>text);
}
patch("const data=p.join(__dirname,'earlier-reference-offsets.json');","const data=process.env.CONTEXT_INPUT;");
patch("for(const row of JSON.parse(fs.readFileSync(data,'utf8'))){","for(const row of JSON.parse(fs.readFileSync(data,'utf8')).filter(x=>x[2]===Number(process.env.REPLAY_CODE))){");
const readers=String.raw`
READ.moSimpleEdgeIdRep_c=(r,o)=>{
 if(!r.checkedPrelude||![10000,11000].includes(r.saveCode))throw Error('unchecked simple edge representation');
 const a=r.p;
 if(r.object('simple edge context')!==null)throw Error('simple edge context around '+a);
 o.fr=r.object('simple edge feature');
 if(o.fr?.class!=='moFR_c'||o.fr.at!==a+2)throw Error('simple edge feature around '+a);
 o.word=r.u32();
 if(r.p-a!==18)throw Error('simple edge body width around '+a);
 r.simpleEdges??=[];
 r.simpleEdges.push([o.index,o.at,r.p,o.fr.index,o.fr.ext?.ref??o.fr.ext?.index,o.fr.feature]);
};
function readLaterNamedFaces(r,wanted){
 const face=[...r.classes].find(([i,k])=>k.name==='moCompFace_c');
 if(!face)throw Error('missing prior named face class');
 const tag=Buffer.alloc(2);tag.writeUInt16LE(0x8000|face[0]);
 r.extraFaces=[];
 for(let j=0;j<8&&!r.objects.has(wanted);j++){
  const a=r.p,b=r.b.indexOf(tag,a);
  if(b<a||b-a>1200)throw Error('unchecked gap before named face');
  none(r,a,b);
  r.p=b;
  r.configNamedBody=true;
  let o;
  try{o=r.object('later named part face');}
  finally{r.configNamedBody=false;r.extraFaces.push([a,b,r.p,r.next,o?.index??null]);}
  if(o?.class!=='moCompFace_c')throw Error('expected later named face');
 }
}
`;
patch('const want=new Map()',readers+'const want=new Map()');
const open="try{Replay.object('configuration root');}catch(e){err=e.message;}";
patch(open,`try{
 Replay.object('configuration root');
 for(const slot of [...new Set(relevant.map(x=>x[5]))].sort((a,b)=>a-b)){if(!Replay.staticChecks&&!Replay.objects.has(slot))readLaterNamedFaces(Replay,slot);}
}catch(e){err=e.message;}`);
if(code===10000){
 patch('if(arr.length!==3)','if(![2,3].includes(arr.length))');
 patch('none(r,r.p,first);',`
  // The six bounded f64s occupy bytes 25 through 72 of the plane body.
  for(let j=0;j<6;j++){
   const value=r.b.readDoubleLE(r.p+25+8*j);
   if(!Number.isFinite(value)||Math.abs(value)>1000)throw Error('plane prefix value');
  }
  none(r,r.p+73,first);
 `);
 patch('r.class,r.at,r.end])]);','r.class,r.at,r.end]),Replay.simpleEdges??[],Replay.extraFaces??[]]);');
}else{
 patch('unitChildren,component]);','unitChildren,component,Replay.simpleEdges??[],Replay.extraFaces??[]]);');
}
if(code===10000){
 patch("if(!observedNodes||obj.class!=='moExtObject_c')throw Error('unverified typed document object');","if(!observedNodes||obj.class!=='moExtObject_c')continue;");
 patch("if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')throw Error('copied feature class');","if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')continue;");
}else{
 patch("if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')throw Error('copied feature class');","if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')continue;");
 patch("if(!independentlyTypedComponent)throw Error('component class is not the feature archive class');","if(!independentlyTypedComponent)continue;");
}
const nested=String.raw`
const densityLayout=READ.moDensityUnits_c;
READ.moDensityUnits_c=(r,o)=>{
 if(!r.checkedPrelude||![10000,11000].includes(r.saveCode))return densityLayout(r,o);
 const start=r.p,d=r.bytes(62),f=r.bytes(5);
 if(!Number.isFinite(d.readDoubleLE(8))||f[4]>1)throw Error('density header flags');
 if(f[4]===1){
  o.units=r.object('density length unit');
  if(o.units?.class!=='moLengthUserUnits_c')throw Error('nested density length unit');
 }
 const stop=marked(r,'moFloatNumberUserUnits_c'),rest=stop-r.p;
 if(![0,6].includes(rest))throw Error('density trailing width '+rest+' around '+r.p);
 o.tail=r.bytes(rest);
 r.densities??=[];
 r.densities.push([start,r.p,f[4],o.units?.index??null]);
};
`;
patch('const want=new Map()',nested+'const want=new Map()');
if(code===11000){
 patch("if(arr.length!==3)","if(![3,4].includes(arr.length))");
 patch("if(o.unit.index!==44)throw Error('unexpected component index '+o.unit.index+' around '+r.p);","if(!o.unit.index)throw Error('missing unit component index');");
}
const variant=String.raw`
function readStaticConfigTail(r){
 const trace=[];
 function take(name,legacy=null){
  const a=r.p, before=r.legacy;
  let o;
  if(legacy!==null)r.legacy=legacy;
  try{o=r.object('configuration '+name);}
  finally{r.legacy=before;trace.push([a,r.p,r.next,name,o?.class??null]);r.staticChecks=trace;}
  return inClass(o,name);
 }
 function reach(name,from){
  const end=marked(r,name);
  if(end-from>16000)throw Error('long static configuration '+name);
  none(r,from,end);
  r.p=end;
 }
 if(r.object('static configuration gap')!==null)throw Error('static curvature slot');
 take('gcCurvatureObject_c');
 const a=r.p;
 const plane=r.b.indexOf(decl('moTransRefPlaneData_c'),a);
 const hatch=r.b.indexOf(decl('gcXhatch_c'),a);
 if(plane!==a||!([260,719,1178].includes(hatch-a)))throw Error('static plane width '+(hatch-a));
 const extras=(hatch-a-260)/459;
 const sites=Array.from({length:extras},(_,j)=>a+144+459*j);
 for(const site of sites){
  const t=r.b.readUInt16LE(site);
  if(t<0x8000||r.classes.get(t&0x7fff)?.name!=='moVisualProperties_c'||!isVisual(r.b,site))
   throw Error('unverified reused visual at '+site);
 }
 r.visEnd=new Map(sites.map((site,j)=>[site,sites[j+1]??hatch]));
 r.staticPlane=sites[0]??hatch;
 take('moTransRefPlaneData_c');
 for(const site of sites){
  if(r.p!==site)throw Error('unexpected reused visual boundary');
  take('moVisualProperties_c');
 }
 if(r.p!==hatch)throw Error('unchecked static hatch boundary');
 const pre=r.p;
 const material=marked(r,'moMaterial_c');
 r.staticHatch=material;
 take('gcXhatch_c',r.saveCode===10000);
 take('moMaterial_c');
 take('uoModelData_c',r.saveCode===10000);
 readStaticAtoms(r,take);
 take('moRelMgr_c');
 r.staticEnv=true;
 try{take('moEnvFolder_c');}finally{r.staticEnv=false;}
 if(!r.noPostEnvironmentList)take('suObList');
 const countAt=r.p;
 const count=r.u32();
 if(count!==0||classAt(r.b,r.p)!=='moView_c')throw Error('static camera count '+count+' around '+countAt);
 for(let j=0;j<10;j++){
  const a=r.p,t=r.b.readUInt16LE(a);
  const name=t===65535?classAt(r.b,a):r.classes.get(t&0x7fff)?.name;
  if(name!=='moView_c'||t<0x8000)throw Error('static camera class around '+a);
  take('moView_c');
 }
 let color=r.p;
 while(color<r.p+200&&classAt(r.b,color)!=='moFeatColorTab_c')color++;
 if(classAt(r.b,color)!=='moFeatColorTab_c')throw Error('no feature color boundary');

 if(color-r.p>200)throw Error('configuration camera tail too wide '+(color-r.p));
 r.cameraTail=[r.p,color];
 none(r,r.p,color);
 r.p=color;
 take('moFeatColorTab_c');
 take('moSketchBlockMgr_c');
 take('moPMarkRecord_c');
 while(r.p<r.b.length){
  const a=r.p,t=r.b.readUInt16LE(a),name=t===65535?classAt(r.b,a):r.classes.get(t&0x7fff)?.name;
  if(!name||t<0x8000)throw Error('static tail object class around '+a);
  take(name);
 }
}
function readStaticAtoms(r,take){
 const p=18+r.b.readUInt32LE(14), end=p+4+r.b.readUInt32LE(p);
 if(end!==r.b.length||p+18!==r.p)throw Error('atom table length boundary');
 const q=p+4;
 if(r.b.subarray(q,q+6).some(Boolean))throw Error('counted atom header');
 const high=r.b.readUInt32LE(q+6),count=r.b.readUInt32LE(q+10);
 if(count<1||count>40000)throw Error('counted atom length');
 r.realAtoms=true;
 const ids=new Set();
 try{
  for(let j=0;j<count;j++){
   const o=take('moAtom_c');
   if(o.atomId<101||o.atomId>high||ids.has(o.atomId))throw Error('counted atom id');
   ids.add(o.atomId);
  }
 }finally{r.realAtoms=false;}
 const version=r.u32(),max=r.u32(),x=r.u32(),n=x&0x0fffffff;
 if(x>>>28!==(n?2:1)||n>65535)throw Error('ghost table header');
 const used=new Set();
 for(let j=0;j<n;j++){
  const id=r.u32(),type=r.u32(),a=r.u32(),flag=r.i32(),present=r.u32();
  if(id<=10000||id>max||used.has(id)||a>1||flag!==-1||present!==Number(type!==0))throw Error('ghost item');
  used.add(id);
  if(present)r.i32();
  if(r.u32()||r.u32())throw Error('ghost tail');
 }
 if(!r.b.subarray(r.p,r.p+16).equals(decl('moRelMgr_c')))throw Error('no style record after ghosts');
 r.atomProof=[p,q,count,version,n,r.p,r.next];
}
const originalAtom=READ.moAtom_c;
READ.moAtom_c=(r,o)=>{
 if(!r.realAtoms)return originalAtom(r,o);
 r.atomNode=true;
 try{o.node=r.object('configuration atom name');}finally{r.atomNode=false;}
 if(o.node&&o.node.class!=='moNodeName_c')throw Error('atom name object');
 const f=[r.u32(),r.u32(),r.i32(),r.u32()];
 if(f.join(',')!=='1,1073741824,-1,0')throw Error('atom name head');
 if(r.saveCode>=10000&&r.str()!=='')throw Error('atom name spacer');
 if(r.u32())throw Error('atom optional word');
 const w=Array.from({length:15},()=>r.u32());
 if(w[0]||w[1]||w[6]||w[7]||w[10]!==0xffffffff||![3,6].includes(w[14]))throw Error('atom flags');
 o.atomId=w[2];
};
const originalAtomNode=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{
 if(r.atomNode){o.atomLabel=r.str();return;}
 return originalAtomNode(r,o);
};
const previousEnvironment=READ.moEnvFolder_c;
const FE=require(p.join(archive,'archive.js')).feature;
READ.moEnvFolder_c=(r,o)=>{
 if(!r.staticEnv||r.saveCode!==10000)return previousEnvironment(r,o);
 FE(r,o);
 o.tail=r.u16();
 const slots=[];
 for(let n=0;n<=16;n+=2){
  const t=r.b.readUInt16LE(r.p+n);
  if(t<0x8000||r.classes.get(t&0x7fff)?.name!=='suObList')continue;
  if(r.b.readUInt16LE(r.p+n+2)||r.b.readUInt32LE(r.p+n+4)||classAt(r.b,r.p+n+8)!=='moView_c')continue;
  if(!r.b.subarray(r.p,r.p+n).some(Boolean))slots.push(n);
 }
 if(!slots.length&&!r.b.subarray(r.p,r.p+10).some(Boolean)&&classAt(r.b,r.p+10)==='moView_c'){
  r.noPostEnvironmentList=true;
  o.unknown=r.bytes(6);
 }else{
  if(slots.length!==1)throw Error('unverified list after code-10000 environment');
  o.unknown=r.bytes(slots[0]);
 }
};
const originalEnvironmentNode=READ['@node'];
READ['@node']=(r,o,inline)=>{
 if(!r.staticEnv||r.saveCode!==10000||inline)return originalEnvironmentNode(r,o,inline);
 o.name=r.str();
 o.a=r.u32();o.flags=r.u32();o.id=r.u32();o.b=r.u32();
 o.prefix=r.bytes(10);
 const n=r.u16();
 if(n>8)throw Error('environment child count '+n+' around '+r.p);
 o.children=[];
 for(let j=0;j<n;j++)o.children.push(r.object('environment node child'));
 r.bytes(47);
 if(!r.b.subarray(r.p,r.p+3).equals(W))throw Error('environment node tail string around '+r.p);
 o.tailName=r.str();
 const e=r.bytes(56);
 if(e.readUInt16LE(54)!==2||e.readUInt32LE(42)!==0xffffffff)throw Error('environment node tail words');
 o.state=r.u32();
};
for(const kind of ['moAmbientLight_c','moDirectionLight_c']){
 const prev=READ[kind];
 READ[kind]=(r,o)=>{
  if(!r.staticEnv||r.saveCode!==10000)return prev(r,o);
  FE(r,o);
  o.intensity=r.vec();
  o.color=r.u32();
  o.words=[r.u32(),r.u32(),r.u32(),r.u32()];
  o.label=r.str();
  const a=r.p,tailOptions=[];
  for(let j=a;j<a+80;j++)if(r.b.readDoubleLE(j)===1&&r.b.readUInt32LE(j+8)<=1&&
    r.b.readDoubleLE(j+12)===16&&r.b.readUInt32LE(j+20)===0)tailOptions.push(j);
  if(tailOptions.length!==1)throw Error('unverified environment light tail at '+a);
  const [u]=tailOptions;
  none(r,a,u);
  o.unknown=r.bytes(u-a);
  o.tail=[r.f64(),r.u32(),r.f64(),r.u32()];
  if(kind==='moDirectionLight_c'){
   o.limits=[r.f64(),r.f64()];
   o.opaque=r.bytes(16);
  }
  r.lights??=[];
  r.lights.push([o.index,o.class,o.at,u,r.p]);
 };
}
const storedView=READ.moView_c;
READ.moView_c=(r,o)=>{
 if(!r.staticChecks||![10000,11000].includes(r.saveCode))return storedView(r,o);
 o.name=r.str();
 if(!o.name.startsWith('*'))throw Error('static model view name');
 o.rotFlag=r.u8();
 if(o.rotFlag>1)throw Error('static model rotation flag');
 if(o.rotFlag)r.bytes(72);
 const a=r.p;
 const width=117;
 o.block=r.bytes(width);
 o.number=o.block.readUInt32LE(85);
 if(o.number>9||o.block.readDoubleLE(24)!==1||o.block.readDoubleLE(58)!==1)throw Error('static model view fields at '+a);
};
const standardSketchBlock=READ.moSketchBlockMgr_c,standardAnn=READ.moAnnotationView_c;
READ.moSketchBlockMgr_c=(r,o)=>{
 if(!r.staticChecks)return standardSketchBlock(r,o);
 const a=r.p,view=marked(r,'moAnnotationView_c'),list=view-4;
 if(list<a||list-a>240)throw Error('annotation setup width');
 const tag=r.b.readUInt16LE(list);
 if(tag<0x8000||r.classes.get(tag&0x7fff)?.name!=='suObList')
  throw Error('annotation list class around '+list);
 const n=r.b.readUInt16LE(list+2);
 if(n<1||n>250)throw Error('annotation list count');
 if(r.saveCode===10000&&list-a===163&&r.b.subarray(a+123,a+131).equals(Buffer.from('cabed00181d25729','hex'))){
  none(r,a,a+123);
  none(r,a+131,list);
 }else none(r,a,list);
 r.p=list;
 r.staticAnnotation=true;
 try{o.views=r.object('static annotations');}finally{r.staticAnnotation=false;}
 if(o.views?.class!=='suObList'||o.views.items.length!==n)throw Error('annotation list');
 if(o.views.items.some(v=>v?.class!=='moAnnotationView_c'))throw Error('annotation list entry');
 const t=r.p,tail=marked(r,'moPMarkRecord_c'),m=r.u32(),c=r.u32();
 const high=Math.max(...o.views.items.map(v=>v.number));
 if((m!==high&&m!==high+1)||c!==199)throw Error('annotation ending words around '+t);
 if(r.saveCode===10000&&tail-r.p===34){
  r.u32();
 }else if(tail-r.p!==30){
  const n=r.u32();
  if(n>1024||tail-r.p!==30+4*n)throw Error('annotation optional list width around '+r.p);
  for(let j=0;j<n;j++){
   const no=r.u32();
   if(no<199||no>4096)throw Error('annotation optional list number around '+r.p);
  }
 }
 none(r,r.p,tail);
 r.p=tail;
 r.annotationProof=[list,view,n,t,tail,high,o.views.items.map(v=>[v.index,v.at,v.end,v.number])];
};
READ.moAnnotationView_c=(r,o)=>{
 if(!r.staticAnnotation)return standardAnn(r,o);
 o.name=r.str();
 if(!o.name||/[\x00-\x1f]/.test(o.name))throw Error('annotation view name');
 const rot=r.u8();
 if(rot>1)throw Error('annotation view rotation flag');
 if(rot)r.bytes(72);
 const a=r.p;
 const b=r.bytes(117);
 o.number=b.readUInt32LE(85);
 if(o.number<199||o.number>4096||b.readDoubleLE(24)!==1)throw Error('annotation fields around '+a);
 r.bytes(32);
};
function markCandidateWords(r){
 const q=r.b,m=q.indexOf(decl('moPMarkRecord_c')),z=q.indexOf(decl('moPrtExplViewManager_c'),m+1);
 const out=[];
 for(let a=m+decl('moPMarkRecord_c').length;a+16<z;a++){
  const t=q.readUInt16LE(a),cls=t>0x8000&&t<0xffff?r.classes.get(t&0x7fff)?.name:null;
  if(cls)out.push([a-m,cls,t,q.subarray(a-8,a+26).toString('hex')]);
 }
 return out;
}
function lastManagerFields(r){
 const b=r.b,a=b.indexOf(decl('moPrtExplViewManager_c')),x=a+decl('moPrtExplViewManager_c').length;
 if(a<0)return null;
 let extra=[];
 for(let j=x;j+2<b.length;j++){
  const t=b.readUInt16LE(j);
  const c=t>0x8000&&t<0xffff?r.classes.get(t&0x7fff)?.name:null;
  const literal=classAt(b,j);
  if(c||literal)extra.push([j-x,c??literal,t]);
 }
 return [a,x,b.length,b.subarray(x,Math.min(b.length,x+150)).toString('hex'),extra];
}
const standardExploded=READ.moPrtExplViewManager_c;
READ.moPrtExplViewManager_c=(r,o)=>{
 if(!r.staticChecks||r.saveCode!==10000)return standardExploded(r,o);
 const a=r.p,end=r.b.length;
 if(end-a!==195)throw Error('code-10000 exploded payload width');
 const q=r.b;
 if(q.readUInt16LE(a)!==0||q.readUInt32LE(a+2)!==0||q.readUInt32LE(a+6)!==0x40000000||
    q.readUInt32LE(a+10)===0||q.readUInt32LE(a+10)>=0x80000000)
  throw Error('legacy exploded inline header');
 none(r,a,end);
 r.p=end;
 r.explodedProof=[o.at,q.readUInt32LE(a+10),r.p,end-a];
};
function checkLegacyMarkCandidates(r,a,z){
 const b=r.b;
 const out=[];
 function objectRole(p){
  if(p+2>b.length)return null;
  const t=b.readUInt16LE(p);
  if(t===0xffff)return classAt(b,p);
  if(t>=0x8000)return r.classes.get(t&0x7fff)?.name??null;
  return r.objects.get(t)?.class??null;
 }
 for(let j=a;j<z-1;j++){
  if(classAt(b,j)||b.readUInt16LE(j)===0x7fff)throw Error('unread declaration or wide tag around '+j);
  const t=b.readUInt16LE(j);
  if(t<=0x8000||t>=0xffff)continue;
  const cls=r.classes.get(t&0x7fff)?.name;
  if(!cls)continue;
  const x=b.readUInt32LE(j+2);
  const role=objectRole(j+2);
  const kind=cls.endsWith('Units_c')&&x>4096?'unitEnum':
   cls==='moHeader_c'&&role!=='su_CStringArray'&&role!=='CStringArray'?'headerArray':
   cls==='moExtObject_c'&&role!=='moCStringHandle_c'?'documentHandle':
   cls==='moAtom_c'&&x%65536!==0&&role!=='moNodeName_c'?'atomName':null;
  if(!kind)throw Error('unread possible '+cls+' around '+j);
  out.push([j,t,cls,kind]);
 }
 r.falseMarkTags=out;
}
const stdConfigMark=READ.moPMarkRecord_c;
READ.moPMarkRecord_c=(r,o)=>{
 if(!r.staticChecks||![10000,11000].includes(r.saveCode))return stdConfigMark(r,o);
 const a=r.p, last=marked(r,'moPrtExplViewManager_c');
 if(r.saveCode===10000){
  o.version=r.u32();
  if(o.version===4){
   if(r.u32()!==1||r.u32()!==1)throw Error('code-10000 marked-view header');
   o.values=[[r.u32(),r.u16()]];
   none(r,r.p,r.p+36);
   o.unknown=r.bytes(36);
  }else if(o.version===57){
   const k=a+193,t=r.b.readUInt16LE(k),n=r.b.readUInt16LE(k+4);
   if(r.b.readUInt32LE(a+4)||r.b.readUInt32LE(a+8)||r.classes.get(t&0x7fff)?.name!=='suObList'||
      r.b.readUInt16LE(k+2)!==1||r.classes.get(n&0x7fff)?.name!=='moAnnotationView_c')
    throw Error('code-10000 alternate marked-view prefix');
   none(r,r.p,k);
   o.unknown=r.bytes(k-r.p);
  }else throw Error('code-10000 marked-view header');
  r.staticAnnotation=true;
  try{o.views=r.object('checked mark view list');}finally{r.staticAnnotation=false;}
  if(o.views?.class!=='suObList'||o.views.items.length!==1||o.views.items[0]?.class!=='moAnnotationView_c')
   throw Error('code-10000 mark view list');
  const z=r.p;
  if(last-z>64||last<z)throw Error('code-10000 mark trailing width '+(last-z));
  none(r,z,last);
  o.tail=r.bytes(last-z);
 }else{
  o.version=r.u32();
  if(o.version!==3||r.u32()!==1)throw Error('configuration mark header');
  const n=r.u32();if(n>1024)throw Error('configuration mark entry count');
  o.values=[];
  for(let j=0;j<n;j++)o.values.push([r.u32(),r.u16()]);
  const f=[r.u32(),r.u32(),r.u32(),r.u32(),r.u32()];
  if(f.join(',')!=='0,0,20,0,20'||r.bytes(16).some(Boolean))throw Error('configuration mark array tail');
  o.views=r.object('configuration mark empty view list');
  if(o.views?.class!=='suObList'||o.views.items.length)throw Error('configuration mark view list');
  if(r.u32()||r.str()!==''||r.str()!=='')throw Error('configuration mark options');
  const z=r.p;
  if(last-z!==23)throw Error('configuration mark last width '+(last-z));
  none(r,z,last);
  r.p=last;
 }
 r.markProof=[a,last,o.values?.length??null,o.views?.index??null];
};
const knownPlane=READ.moTransRefPlaneData_c;
READ.moTransRefPlaneData_c=(r,o)=>{
 if(!r.staticPlane)return knownPlane(r,o);
 const a=r.p;
 for(let j=0;j<6;j++)if(!Number.isFinite(r.b.readDoubleLE(a+25+8*j)))throw Error('static plane size');
 if(r.b.readUInt16LE(a+80)===0x80bf&&r.classes.get(0xbf)?.name==='moForceUnits_c'&&
    r.b.readUInt32LE(a+82)>4096&&[73,81,89].every(j=>Number.isFinite(r.b.readDoubleLE(a+j)))){
  r.falsePlaneTag=a+80;
  none(r,a+73,a+80);
  none(r,a+81,a+97);
 }else none(r,a+73,a+97);
 if(!Number.isFinite(r.b.readDoubleLE(a+97)))throw Error('static plane scalar');
 none(r,a+105,r.staticPlane);
 r.p=r.staticPlane;
 r.staticPlane=0;
};
const staticHatch=READ.gcXhatch_c;
READ.gcXhatch_c=(r,o)=>{
 if(!r.staticHatch)return staticHatch(r,o);
 staticHatch(r,o);
 if(r.p>r.staticHatch||r.staticHatch-r.p>12)throw Error('static hatch end '+r.p+' wanted '+r.staticHatch);
 none(r,r.p,r.staticHatch);
 r.p=r.staticHatch;
 r.staticHatch=0;
};
`;
patch('const want=new Map()',variant+'const want=new Map()');
patch("if(limit<r.p)throw Error('missing first typed named component');",
 "if(limit<r.p){readStaticConfigTail(r);return;}");
const timeline=String.raw`
function summarizeConfig(r){
 const data=r.b, start=r.p, out=[];
 for(let a=start;a+10<data.length;a++){
  const name=classAt(data,a);
  const t=data.readUInt16LE(a);
  if(name)out.push([a,name]);
  else if(t>=0x8000&&t<0xffff&&[
   'moLengthUserUnits_c','moNodeName_c','moVisualProperties_c','moAtom_c',
   'moPart_c','moUnitComponent_c','moExtObject_c','moFR_c','suObList'
  ].includes(r.classes.get(t&0x7fff)?.name))
   out.push([a,r.classes.get(t&0x7fff).name,'short',t&0x7fff]);
 }
 return out.slice(0,110);
}
`;
patch('const want=new Map()',timeline+'const want=new Map()');
patch('Replay.extraFaces??[]]);','Replay.extraFaces??[],summarizeConfig(Replay),Replay.staticChecks??null,Replay.atomProof??null,Replay.cameraTail??null,Replay.annotationProof??null,Replay.markProof??null,lastManagerFields(Replay),Replay.explodedProof??null,markCandidateWords(Replay),Replay.falsePlaneTag??null,[...Replay.classes].map(([id,c])=>[id,c.name,c.schema]),[...Replay.objects].map(([id,o])=>[id,o.class,o.at,o.end??null,o.id??o.node?.id??null])]);');
vm.compileFunction(src,['require','__dirname'])(createRequire(path),p.dirname(path));
