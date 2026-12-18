'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const specific=p.resolve(__dirname,'../EXP079');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(specific,'archive.js'));
require(p.join(specific,'config0.js'));
const out=[];
const atomNode=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{
 if(r.configAtomNode){o.label=r.str();return;}
 return atomNode(r,o);
};
READ.moAtom_c=(r,o)=>{
 r.configAtomNode=true;
 try{o.node=r.object('configuration atom name');}finally{r.configAtomNode=false;}
 if(o.node&&o.node.class!=='moNodeName_c')throw Error('unchecked configuration atom name');
 const a=[r.u32(),r.u32(),r.i32(),r.u32()];
 if(a.join(',')!=='1,1073741824,-1,0')throw Error('configuration atom head');
 if((r.saveCode>=10000&&r.str()!=='')||r.u32()!==0)throw Error('configuration atom spacer');
 const w=Array.from({length:15},()=>r.u32());
 if(w[0]||w[1]||w[6]||w[7]||w[10]!==0xffffffff||![3,6].includes(w[14]))
  throw Error('configuration atom fixed words');
 o.atomId=w[2];o.atomKind=w[14];
};
function continueAtoms(r){
 const b=r.b, bodyEnd=r.p, sizeAt=18+b.readUInt32LE(14);
 const end=sizeAt+4+b.readUInt32LE(sizeAt);
 if(end!==b.length||sizeAt<bodyEnd)throw Error('configuration second block length');
 for(let j=bodyEnd;j<sizeAt;j++){
  const t=b.readUInt16LE(j);
  const size=t===0xffff&&j+6<sizeAt?b.readUInt16LE(j+4):0;
  const literal=size>=4&&size<=64&&j+6+size<=sizeAt&&b.readUInt16LE(j+2)<=9&&
   /^[A-Za-z_][A-Za-z0-9_]+$/.test(b.subarray(j+6,j+6+size).toString('ascii'));
  if(t===0x7fff||literal||t>=0x8000&&r.classes.has(t&0x7fff))
   throw Error('possible allocation in model atom tail at '+j);
 }
 r.p=sizeAt+4;
 if(r.bytes(6).some(Boolean))throw Error('configuration atom counted header zeros');
 const high=r.u32(), n=r.u32(), start=r.next, result=[];
 const ids=new Set();
 if(n>1000)throw Error('unverified atom count');
 for(let j=0;j<n;j++){
  const o=r.object('counted configuration atom');
  if(o?.class!=='moAtom_c'||o.atomId<101||o.atomId>high||ids.has(o.atomId))
   throw Error('unverified configuration atom identity');
  ids.add(o.atomId);
  result.push([o.index,o.at,o.atomId,o.atomKind,o.node?.index??null]);
 }
 const version=r.u32(),gh=r.u32(),pack=r.u32(),count=pack&0x0fffffff, ghosts=[];
 if((pack>>>28)!==(count?2:1)||count>5000)throw Error('configuration ghost count');
 for(let j=0;j<count;j++){
  const id=r.u32(),type=r.u32(),a=r.u32(),flag=r.i32(),present=r.u32();
  if(id<=10000||id>gh||a>1||flag!==-1||present!==Number(type!==0))
   throw Error('configuration ghost row');
  const hint=present?r.i32():null;
  if(r.u32()||r.u32())throw Error('configuration ghost tail');
  ghosts.push([id,type,hint]);
 }
 if(!b.subarray(r.p,r.p+16).equals(decl('moRelMgr_c')))throw Error('configuration style start');
 r.atomProof=[bodyEnd,sizeAt,start,r.next,version,high,n,gh,result,ghosts];
}
const originalModel=READ.uoModelData_c;
const originalComp=READ['@comp'];
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);

READ.uoModelData_c=(r,o)=>{
 if(r.saveCode!==7000)return originalModel(r,o);
 const start=r.p,stop=18+r.b.readUInt32LE(14);
 if(stop-start!==30||stop+4+r.b.readUInt32LE(stop)!==r.b.length)
  throw Error('legacy first-block model-data width');
 o.opaque=r.bytes(30);
};
const inheritedHeader=READ.moHeader_c, inheritedExt=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(r.saveCode!==7000||!r.readOldDocument)return inheritedExt(r,o);
 o.h=[r.object('legacy document path'),r.object('legacy document title')];
 if(o.h.some(o=>o.class!=='moCStringHandle_c'))throw Error('legacy document handle class');
 if(![2,3].includes(r.u8())||r.u16())throw Error('legacy document header');
 o.stamp=r.u32();
 r.bytes(17);
 o.configStart=r.p;
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('legacy document configuration CString');
 o.config=r.str();
 o.configEnd=r.p;
 o.laterWord=r.bytes(12);
};
READ.moExtObjectList_c=(r,o)=>{
 const n=r.count();
 if(n!==1)throw Error('unexpected counted document list');
 o.items=[r.object('legacy header listed document')];
 if(o.items[0].class!=='moExtObject_c')throw Error('document list item');
};
READ.moHeader_c=(r,o)=>{
 if(r.saveCode!==7000)return inheritedHeader(r,o);
 o.authors=r.object('authors');o.s=r.object('header strings');o.logs=r.object('feature log');
 if(o.logs?.class!=='suObList'||o.logs.end!==r.p)throw Error('legacy feature log end');
 const log=r.p;
 o.modified=r.u32();o.related=r.u32();
 r.readOldDocument=true;
 try{
  o.list=r.object('legacy header document list');
  if(o.list?.class!=='moExtObjectList_c')throw Error('legacy header document list class');
  o.secondStart=r.p; o.slot0=r.u32();
  o.current=r.object('legacy header current document');
  if(o.current?.class!=='moExtObject_c')throw Error('legacy header extra document class');
  o.slot1=r.u32();
 }finally{r.readOldDocument=false;}
 const from=r.p;const endpoint=r.b.indexOf(decl('moNodeName_c'),from);
 if(endpoint-from!==142)throw Error('legacy header tail width');
 const collisions=[];
 for(let p=from;p<endpoint-1;p++){
  const t=r.b.readUInt16LE(p);
  if(t===0x7fff||t&0x8000&&r.classes.has(t&0x7fff))collisions.push([p,t,'short']);
  if(t===0xffff&&p+6<endpoint){
   const width=r.b.readUInt16LE(p+4),ver=r.b.readUInt16LE(p+2);
   if(width>=4&&width<=64&&p+6+width<=endpoint&&ver<=9&&
      /^[A-Za-z_][A-Za-z0-9_]+$/.test(r.b.subarray(p+6,p+6+width).toString('ascii')))
    collisions.push([p,t,'literal']);
  }
 }
 r.legacyDocs=[log,from,endpoint,collisions,o.list.index,
   [o.list.items[0],o.current].map(z=>[z.index,z.at,z.end,z.configStart,z.configEnd,z.config,z.h.map(t=>[t.index,t.class,t.s])])];
 if(collisions.length!==1||collisions[0][0]-from!==38||r.classes.get(collisions[0][1]&0x7fff)?.name!=='suObList')
  throw Error('legacy header tail has unexpected nested objects');
 r.p=collisions[0][0];
 const post=r.object('legacy header tail list');
 if(post.class!=='suObList'||post.items.length!==0||endpoint-r.p!==100)
  throw Error('legacy header tail list width '+r.p+' / '+endpoint+' / '+post.items.length);
 r.legacyDocs.push([post.at,post.end,post.index,post.items.length]);
 r.p=endpoint;
};

const oldNodeReader=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{
 const wasPart=r.partNode;oldNodeReader(r,o);
 if(r.saveCode!==7000||!wasPart)return;
 if(r.u32()||!r.b.subarray(r.p,r.p+26).equals(decl('moVisualProperties_c')))
  throw Error('legacy part node continuation '+r.p);
 r.checkedOldPartName=o.name;
 r.partNode=false;
};
const oldVisual=READ.moVisualProperties_c;
READ.moVisualProperties_c=(r,o)=>{
 if(r.saveCode!==7000||!r.checkedOldPartName)return oldVisual(r,o);
 const mark=decl('moUnitsTable_c'),start=r.p,end=r.b.indexOf(mark,start);
 if(![903,1035].includes(end-start))throw Error('legacy first visual width '+(end-start));
 const possible=[];
 for(let p=start;p<end-1;p++){
  const t=r.b.readUInt16LE(p);
  if(t===0x7fff||t&0x8000&&r.classes.has(t&0x7fff))possible.push([p,t]);
  if(t===0xffff&&p+6<end){
   const n=r.b.readUInt16LE(p+4);
   if(n>=4&&n<=64&&p+6+n<=end&&r.b.readUInt16LE(p+2)<=9&&
      /^[A-Za-z_][A-Za-z0-9_]+$/.test(r.b.subarray(p+6,p+6+n).toString('ascii')))possible.push([p,t]);
  }
 }
 r.oldVisualProof=[start,end,possible];
 if(possible.length)throw Error('legacy first visual may allocate objects');
 r.p=end;
};

const readOldObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 if(this.saveCode===7000&&where==='part unitComponent'){
  const old=this.p;
  if(!this.b.subarray(old,old+28).equals(decl('moFrequencyUserUnits_c')))throw Error('legacy extra frequency unit marker');
  const extra=readOldObject.call(this,'part extra frequency unit');
  if(extra.class!=='moFrequencyUserUnits_c'||extra.end-old!==76||
     !this.b.subarray(this.p,this.p+23).equals(decl('moUnitComponent_c')))throw Error('legacy unit continuation');
  this.freqProof=[extra.at,extra.end,extra.index];
 }
 return readOldObject.call(this,where);
};
const oldPlaneData=READ.moTransRefPlaneData_c;
READ.moTransRefPlaneData_c=(r,o)=>{
 oldPlaneData(r,o);
 if(r.saveCode!==7000)return;
 const start=r.p,t=r.bytes(18);
 if(!r.b.subarray(r.p,r.p+16).equals(decl('gcXhatch_c')))throw Error('legacy plane setting trailer');
 for(let a=0;a+2<=t.length;a++){
  const x=t.readUInt16LE(a);
  if(x===0x7fff||x===0xffff||x&0x8000&&r.classes.has(x&0x7fff))throw Error('unexpected legacy plane allocation');
 }
 o.readTrailer=[start,r.p,t.toString('hex')];
};

const originalMaterial=READ.moMaterial_c;
READ.moMaterial_c=(r,o)=>{
 originalMaterial(r,o);
 if(r.saveCode!==7000)return;
 const p=r.p,w=r.u32();
 if(!r.b.subarray(r.p,r.p+19).equals(decl('uoModelData_c')))throw Error('legacy material continuation');
 r.materialTrailer=[p,w];
};

const originalPart=READ.moPart_c;
READ.moPart_c=(r,o)=>{
 if(r.saveCode!==7000)return originalPart(r,o);
 o.size=r.u32(); o.header=r.object('part header');
 if(o.header?.class!=='moHeader_c')throw Error('legacy part header class');
 r.partNode=true;
 for(const [k,w] of [
  ['node','moNodeName_c'],['visual','moVisualProperties_c'],['units','moUnitsTable_c'],
  ['unitComponent','moUnitComponent_c'],['slot1',null],['curvature','gcCurvatureObject_c'],
  ['planeDefaults','moTransRefPlaneData_c'],['hatch','gcXhatch_c'],
  ['material','moMaterial_c'],['modelData','uoModelData_c']
 ]){
  const item=r.object('part '+k);
  if((item?.class??null)!==w)throw Error('legacy first-block object '+k);
  o[k]=item;
 }
 continueAtoms(r);
 r.legacyGhostEnd=r.p;
 const style=r.object('legacy style manager');
 if(style?.class!=='moRelMgr_c')throw Error('legacy style class');
 const off=r.p;
 const p=r.object('legacy following style');
 if(p?.class!=='moLengthParameter_c')throw Error('legacy style parameter class');
 r.styleProof=[style.at,style.end,style.index,style.objects.map(x=>[x.at,x.end,x.index]),off,r.p,p.index];
 const mid=r.bytes(r.styleTail7000??5);if(!r.b.subarray(r.p,r.p+19).equals(decl('moEnvFolder_c')))throw Error('legacy environment boundary');
 const env=r.object('legacy environment');
 if(env?.class!=='moEnvFolder_c')throw Error('legacy environment class '+r.p);
 r.envProof=[env.at,env.end,env.index];
 const list=r.object('legacy environment settings list');
 if(list?.class!=='suObList'||list.items.length)throw Error('legacy environment settings list');
 o.views=[];
 for(let j=0;j<10;j++){
  const at=r.p, view=r.object('legacy model view');
  if(view?.class!=='moView_c')throw Error('legacy view class at '+at);
  o.views.push(view);
 }
 r.legacyViewProof=[list.at,list.end,list.index,o.views.map(x=>[x.at,x.end,x.index,x.number,x.hasRot])];
 const tail=[r.u8(),r.u32(),r.u32()];
 const col=r.object('legacy feature color table');
 if(col?.class!=='moFeatColorTab_c')throw Error('legacy color class; view tail '+tail);
 r.legacyColorProof=[tail,col.at,col.end,col.index];
 const sketches=r.object('legacy annotated sketches');
 if(sketches?.class!=='moSketchBlockMgr_c')throw Error('legacy sketch block manager');
 r.legacySketchProof=[sketches.at,sketches.end,sketches.index];
 const mark=r.object('legacy mark record');
 if(mark?.class!=='moPMarkRecord_c')throw Error('legacy mark class');
 r.legacyMarkProof=[mark.at,mark.end,mark.index,mark.n??null];
 const explode=r.object('legacy exploded view manager');
 if(explode?.class!=='moPrtExplViewManager_c')throw Error('legacy exploded class');
 r.legacyExplodeProof=[explode.at,explode.end,explode.index];
 if(r.p!==r.b.length)throw Error('legacy residual '+(r.b.length-r.p));



};




function checkNoObjects(r,a,z){
 for(let p=a;p<z-1;p++){
  const t=r.b.readUInt16LE(p);
  const n=t===0xffff&&p+6<=z?r.b.readUInt16LE(p+4):0;
  if(t===0x7fff||t&0x8000&&r.classes.has(t&0x7fff)||
     n>=4&&n<=64&&p+6+n<=z&&r.b.readUInt16LE(p+2)<=9&&
      /^[A-Za-z_][A-Za-z0-9_]+$/.test(r.b.subarray(p+6,p+6+n).toString('ascii')))
   throw Error('possible archived object at '+p);
 }
}
const oldSketchBlock=READ.moSketchBlockMgr_c, oldAnnotation=READ.moAnnotationView_c;
READ.moAnnotationView_c=(r,o)=>{
 if(r.saveCode!==7000||!r.annotation7000)return oldAnnotation(r,o);
 o.name=r.str();o.rot=r.u8();
 if(!o.name||[...o.name].some(q=>q.charCodeAt(0)<32)||![0,1].includes(o.rot))throw Error('legacy annotation name');
 if(o.rot)r.bytes(72);
 const a=r.p, b=r.bytes(97);
 o.number=b.readUInt32LE(85);
 if(o.number<199||o.number>4096||b.readDoubleLE(24)!==1)throw Error('legacy annotation scalar at '+a);
 o.opaque=r.bytes(30);
};
READ.moSketchBlockMgr_c=(r,o)=>{
 if(r.saveCode!==7000)return oldSketchBlock(r,o);
 const a=r.p, first=r.b.indexOf(decl('moAnnotationView_c'),a),list=first-4;
 if(list-a!==163)throw Error('legacy annotation manager prelude');
 checkNoObjects(r,a,list);
 const n=r.b.readUInt16LE(list+2);
 if(n<1||n>32||r.classes.get(r.b.readUInt16LE(list)&0x7fff)?.name!=='suObList')throw Error('legacy annotation list');
 r.p=list;
 r.annotation7000=true;
 try{o.views=r.object('legacy annotation list');}finally{r.annotation7000=false;}
 if(o.views?.class!=='suObList'||o.views.items.length!==n||
    o.views.items.some(x=>x?.class!=='moAnnotationView_c'))throw Error('legacy annotation children');
 const k=r.p,high=Math.max(...o.views.items.map(x=>x.number));
 const m=r.u32(),limit=r.u32(),stat=r.u32();
 if((m!==high&&m!==high+1)||limit!==199)throw Error('legacy annotation ending names '+JSON.stringify([m,limit,stat,high,k]));
 const mark=r.b.indexOf(decl('moPMarkRecord_c'),r.p);
 if(mark-r.p<30||mark-r.p>70)throw Error('legacy annotation ending count '+(mark-r.p));
 checkNoObjects(r,r.p,mark);
 r.annotList=[a,list,first,n,k,mark,high,m,limit,stat,o.views.items.map(x=>[x.at,x.end,x.index,x.number])];
 r.p=mark;
};
const inheritedView=READ.moView_c;
READ.moView_c=(r,o)=>{
 if(r.saveCode!==7000)return inheritedView(r,o);
 o.name=r.str();o.hasRot=r.u8();
 if(!o.name.startsWith('*')||![0,1].includes(o.hasRot))throw Error('legacy model named view');
 if(o.hasRot)o.rot=[r.vec(),r.vec(),r.vec()];
 const a=r.p;const b=r.bytes(97);
 o.number=b.readUInt32LE(85);
 if(o.number>9||b.readDoubleLE(24)!==1||b.readDoubleLE(58)!==1)throw Error('legacy model view fixed words at '+a);
};
const inheritedDirection=READ.moDirectionLight_c;
READ.moDirectionLight_c=(r,o)=>{
 inheritedDirection(r,o);
 if(r.saveCode!==7000)return;
 const z=r.p;const probe=r.b.readDoubleLE(z-4);const tail=r.bytes(12);
 if(![0,-7.1,-1.8].includes(probe)||tail.subarray(4).some(Boolean))throw Error('unexpected legacy directional light continuation '+probe);
};
const prevEnv=READ.moEnvFolder_c;
READ.moEnvFolder_c=(r,o)=>{
 if(r.saveCode!==7000)return prevEnv(r,o);
 r.legacyEnvNode=true;
 try{return prevEnv(r,o);}finally{r.legacyEnvNode=false;}
};
const prevNode=READ['@node'];
READ['@node']=(r,o,inline)=>{
 if(!r.legacyEnvNode||inline)return prevNode(r,o,inline);
 r.legacyEnvNode=false;
 const a=r.p;
 o.name=r.str(); o.a=r.u32();o.flags=r.u32();o.id=r.u32();o.b=r.u32();
 if(o.id!==6||r.bytes(6).some(Boolean))throw Error('legacy environment prefix at '+a);
 const n=r.u16();
 if(n!==4||!r.b.subarray(r.p,r.p+22).equals(decl('moAmbientLight_c')))throw Error('legacy environment child count');
 o.children=[];
 for(let j=0;j<n;j++){
  const p=r.p,child=r.object('legacy environment child');
  if(child?.class!==(j===0?'moAmbientLight_c':'moDirectionLight_c'))throw Error('legacy light class at '+p);
  o.children.push(child);
 }
 const k=r.p;
 r.bytes(47);
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('legacy environment footer string after '+k);
 o.tailName=r.str();
 const x=r.bytes(56);
 if(x.readUInt16LE(54)!==2||x.readUInt32LE(42)!==0xffffffff)throw Error('legacy environment footer words');
 o.state=r.u32();
 r.childrenRead=[a,k,o.children.map(v=>[v.index,v.at,v.end])];
};

const bookmark=READ.moPMarkRecord_c;
READ.moPMarkRecord_c=(r,o)=>{
 if(r.saveCode!==7000)return bookmark(r,o);
 const a=r.p,z=r.b.indexOf(decl('moPrtExplViewManager_c'),a);
 if(z-a!==337)throw Error('legacy final mark width '+(z-a));
 checkNoObjects(r,a,z);
 r.p=z;
};

const exploded=READ.moPrtExplViewManager_c, oldFeature=require(p.join(specific,'archive.js')).feature;
READ.moPrtExplViewManager_c=(r,o)=>{
 if(r.saveCode!==7000)return exploded(r,o);
 const start=r.p;
 oldFeature(r,o);
 const nodeEnd=r.p;
 if(r.b.length-nodeEnd!==11)throw Error('legacy terminal manager tail width '+(r.b.length-nodeEnd));
 checkNoObjects(r,nodeEnd,r.b.length);
 const b=r.bytes(11);
 o.closure=[start,nodeEnd,r.p,b.readUInt32LE(0),b.readUInt32LE(4),b.readUInt16LE(8),b[10]];
 r.explodeClosure=o.closure;
};

const oldFeatureNode7000=READ['@node'];
READ['@node']=(r,o,inline)=>{
 if(r.saveCode!==7000||!r.featureArchive7000||inline)return oldFeatureNode7000(r,o,inline);
 o.name=r.str();o.a=r.u32();o.flags=r.u32();o.id=r.u32();
 if(o.id===0xffffffff)throw Error('legacy parameter node in feature prelude');
 o.words=r.bytes(10);
 const n=r.u16();
 if(n>128)throw Error('legacy feature child count');
 o.children=[];
 for(let i=0;i<n;i++)o.children.push(r.object('legacy counted feature child'));
 o.attributes=r.bytes(47);
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('legacy feature footer name at '+r.p);
 o.extra=r.str();
 const t=r.bytes(56);
 if(t.readUInt16LE(54)!==2||t.readInt32LE(42)!==-1)throw Error('legacy feature footer fields at '+r.p);
 o.state=r.u32();
};
const oldFav=READ.moFavoriteFolder_c;
READ.moFavoriteFolder_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return oldFav(r,o);
 oldFeature(r,o);
 o.unknown=r.u16();
};

const prevHistory=READ.moHistoryFolder_c,prevHistoryItem=READ.moHistoryFeatItemData_c;
READ.moHistoryFolder_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return prevHistory(r,o);
 oldFeature(r,o);
 const n=r.count();
 if(n!==10)throw Error('legacy history count');
 o.items=[];
 for(let i=0;i<n;i++){
  const p=r.p,v=r.object('legacy history item');
  if(v?.class!=='moHistoryFeatItemData_c')throw Error('legacy history item at '+p);
  o.items.push(v);
 }
};
READ.moHistoryFeatItemData_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return prevHistoryItem(r,o);
 o.raw=r.bytes(18);
 o.comp=r.object('legacy history component');
 if(o.comp?.class!=='moCompFeature_c')throw Error('legacy history component');
};
READ.moCompFeature_c=(r,o)=>{
 o.comp=r.objectAs('@comp','legacy compound feature');
 o.feature=r.u32();
 o.stamp=r.u32();
};
const legacyUnitOnly=READ.moUnitComponent_c,legacyComp=originalComp;
READ.moUnitComponent_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return legacyUnitOnly(r,o);
 return legacyComp(r,o);
};

const prevCabinet=READ.moDetailCabinet_c;
READ.moDetailCabinet_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return prevCabinet(r,o);
 prevCabinet(r,o);
 o.tail=r.u16();
 if(!r.b.subarray(r.p,r.p+27).equals(decl('moSurfaceBodyFolder_c')))throw Error('legacy cabinet end');
};

READ.moCutListFolder_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked cut-list family');
 oldFeature(r,o);
 const from=r.p,z=r.b.indexOf(decl('moCompSolidBody_c'),from);
 if(z-from!==14)throw Error('legacy cut-list body prelude '+(z-from));
 checkNoObjects(r,from,z-4);r.p=z-4;
 const count=r.b.readUInt16LE(r.p+2);
 if(count!==1||r.classes.get(r.b.readUInt16LE(r.p)&0x7fff)?.name!=='suObList')
  throw Error('legacy cut-list body list');
 o.bodies=r.object('legacy cut-list body list');
};
READ.moThinClosingSurfIdRep_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked thin surface naming family');
 o.context=r.object('legacy thin closing context');
 if(o.context!==null)throw Error('unexpected thin closing context');
 o.link=r.object('legacy thin closing feature link');
 if(o.link?.class!=='moFR_c'||o.link.ext?.class!=='moExtObject_c'||o.link.feature!==80)
  throw Error('thin closing source identity');
 r.closingLink=[o.at,o.index,o.link.at,o.link.index,o.link.end,o.link.feature,o.link.stamp,
                o.link.ext.at,o.link.ext.end,o.link.ext.index,o.link.ext.config,
                o.link.ext.h.map(q=>[q.ref,r.objects.get(q.ref)?.class??null])];
 throw Error('checked first feature-local document');
};
const docOlder=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return docOlder(r,o);
 o.h=[r.object('old feature document path'),r.object('old feature document title')];
 if(o.h.some(v=>!v?.ref||r.objects.get(v.ref)?.class!=='moCStringHandle_c'))throw Error('unchecked legacy document handle');
 if(![2,3].includes(r.u8())||r.u16())throw Error('legacy feature document header');
 o.stamp=r.u32();
 o.spacer=r.bytes(17);
 o.configStart=r.p;
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('old feature document configuration string');
 o.config=r.str();o.configEnd=r.p;
 o.rest=r.bytes(12);
};

const seen=new Set();
for(const dir of ['test files original','test files new','test files online']){
 const folder=p.join(root,dir);
 for(const f of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,f)),id=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(id!=='300f9732'||seen.has(id))continue;
  seen.add(id);
  const all=P.streams(raw);
  for(const [name,part] of Object.entries(all)){
   if(!/^Config-[01]$/.test(name))continue;
   const b=Buffer.from(part), mirror=Buffer.from(all[name+'-ResolvedFeatures']);
   const C=new Reader(b,1,{});C.legacy=true;C.saveCode=7000;
   const o=C.object('part');
   if(o?.class!=='moPart_c'||C.p!==b.length||!C.explodeClosure)throw Error('legacy configuration end');
   const R=new Reader(mirror,C.next,{});
   R.classes=new Map(C.classes);R.objects=new Map(C.objects);
   R.saveCode=7000;R.legacy=true;R.featureArchive7000=true;
   const count=R.u16(),top=[];
   if(count!==35)throw Error('legacy feature count');
   for(let i=0;i<count;i++){
    const at=R.p;
    try{
     const node=R.object('top feature');
     if(!node?.class)throw Error('untyped legacy top-level feature');
     top.push([at,node.end,node.index,node.class,node.id]);
    }catch(e){
     if(e.message!=='checked first feature-local document'||!R.closingLink)throw e;
     break;
    }
   }
   if(top.length!==7||R.p!==2720)throw Error('legacy feature prelude');
   const doc=R.objects.get(R.closingLink[9]),tag=R.closingLink[3]-1;
   if(R.classes.get(tag)?.name!=='moFR_c'||doc.class!=='moExtObject_c')throw Error('legacy feature-link namespace');
   out.push({id,name,size:b.length,configEnd:C.p,next:C.next,configClasses:[...C.classes].map(([i,x])=>[i,x.name]),
    partTitle:o.node.name,header:C.legacyDocs,style:C.styleProof,views:C.legacyViewProof,
    env:C.childrenRead,annotations:C.annotList,mark:C.legacyMarkProof,last:C.legacyExplodeProof,
    atom:C.atomProof,frequency:C.freqProof,visual:C.oldVisualProof,featureCount:count,top,link:R.closingLink,
    localConfig:[doc.configStart,doc.configEnd],localTag:tag});
  }
 }
}
if(out.length!==2)throw Error('missing legacy configuration fixture');
console.log(JSON.stringify({rows:out.sort((a,b)=>a.name.localeCompare(b.name))},null,2));
