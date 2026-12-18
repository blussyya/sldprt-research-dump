'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const archive=p.resolve(__dirname,'../EXP079');
const data=p.join(__dirname,'earlier-reference-offsets.json');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(archive,'archive.js'));
require(p.join(archive,'config0.js'));
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
const oldUnit=READ.moUnitComponent_c;
const op=READ['@comp'];
READ.moUnitComponent_c=(r,o)=>{
 if(!r.configNamedBody)return oldUnit(r,o);
 const at=r.p;
 if(r.saveCode!==11000||r.b.readUInt16LE(at)!==2||!r.b.subarray(at+43,at+59).equals(Buffer.alloc(16,255)))
  throw Error('configuration component width unsupported at '+at);
 const legacy=r.legacy;r.legacy=true;
 try{op(r,o);}finally{r.legacy=legacy;}
 r.bytes(24);
};
for(const name of ['moCompSolidBody_c','moCompFace_c']){
 const old=READ[name];
 READ[name]=(r,o)=>{
  if(!r.configNamedBody)return old(r,o);
  o.comp=r.object('configuration named component');
  if(o.comp?.class!=='moUnitComponent_c')throw Error('configuration unit component missing');
  if(name==='moCompFace_c'&&r.u8()!==0)throw Error('configuration component delimiter');
  const chains=r.repChains;r.repChains=true;
  try{o.face=r.object('configuration named face');}finally{r.repChains=chains;}
  if(o.face?.class!=='moFaceRef_c')throw Error('configuration face reference missing');
 };
}
function classAt(b,a){
 if(a+8>b.length||b.readUInt16LE(a)!==0xffff||b.readUInt16LE(a+2)>9)return null;
 const k=b.readUInt16LE(a+4);
 if(k<4||k>64||a+6+k>b.length)return null;
 const n=b.subarray(a+6,a+6+k).toString('ascii');
 return /^[A-Za-z_][A-Za-z0-9_]+$/.test(n)?n:null;
}
const oldVis=READ.moVisualProperties_c;
const W=Buffer.from([255,254,255]);
function isVisual(b,a){
 return a+18<b.length&&b[a+14]===255&&b[a+15]===254&&b[a+16]===255&&
  b.readUInt32LE(a+2)<=0xffffff&&b.readUInt32LE(a+6)===0;
}
function marked(r,name){
 const i=r.b.indexOf(decl(name),r.p);
 if(i<r.p)throw Error('missing '+name+' after '+r.p);
 return i;
}
function none(r,p,z){
 for(let j=p;j<z-1;j++){
  const t=r.b.readUInt16LE(j);
  if(classAt(r.b,j))throw Error('skipped literal class '+classAt(r.b,j)+' around '+j);
  if(t===0x7fff||t>0x8000&&t<0xffff&&r.classes.has(t&0x7fff))
   throw Error('possible skipped short class '+t.toString(16)+' around '+j);
 }
}
READ.moVisualProperties_c=(r,o)=>{
 if(r.saveCode!==11000||!r.checkedPrelude)return oldVis(r,o);
 const one=o.at===r.firstVisual;
 const end=one?r.unitsStart:r.visEnd.get(o.at);
 if(!end)throw Error('unknown visual end around '+r.p);
 if(!r.b.subarray(r.p+12,r.p+15).equals(W)||r.b.readUInt32LE(r.p+4)!==0)
  throw Error('visual header around '+r.p);
 none(r,r.p,end);
 r.p=end;
};
const oldPlane=READ.moTransRefPlaneData_c;
READ.moTransRefPlaneData_c=(r,o)=>{
 if(r.saveCode!==11000||!r.checkedPrelude)return oldPlane(r,o);
 const first=r.visEnd.keys().next().value;
 if(first-r.p!==117)throw Error('plane body width '+(first-r.p)+' around '+r.p);
 none(r,r.p,first);
 r.p=first;
};
const oldExt=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(r.saveCode!==11000||!r.checkedPrelude)return oldExt(r,o);
 o.h=[r.object('ext path'),r.object('ext document')];
 if(o.h.some(z=>z?.class!=='moCStringHandle_c'))throw Error('missing explicit document strings around '+r.p);
 o.flag=r.u8();
 if(![2,3].includes(o.flag)||r.u16())throw Error('wrong document header around '+r.p);
 o.stamp=r.u32();
 const wide=()=>{
  if(!r.b.subarray(r.p,r.p+3).equals(W))throw Error('expected document wide string around '+r.p);
  return r.str();
 };
 o.inline=[wide(),wide()];
 r.bytes(17);
 o.config=wide();
 r.bytes(12);
};
function inClass(o,n){
 if(o?.class!==n)throw Error('expected '+n+', got '+o?.class);
 return o;
}
const oldPart=READ.moPart_c;
READ.moPart_c=(r,o)=>{
 if(r.saveCode!==11000||!r.checkedPrelude)return oldPart(r,o);
 o.h=[r.u32(),r.u32(),r.u32()];
 r.partNode=true;
 o.node=inClass(r.object('part node'),'moNodeName_c');
 r.firstVisual=marked(r,'moVisualProperties_c');
 r.unitsStart=marked(r,'moUnitsTable_c');
 if(r.p!==r.firstVisual)throw Error('part visual is not next');
 o.visual=inClass(r.object('part visual'),'moVisualProperties_c');
 o.units=inClass(r.object('part units'),'moUnitsTable_c');
 if(![16,17].includes(o.units.units.length))throw Error('unit count');
 o.unit=inClass(r.object('part unit component'),'moUnitComponent_c');
 if(o.unit.index!==44)throw Error('unexpected component index '+o.unit.index+' around '+r.p);
 const face=r.b.indexOf(decl('moCompFace_c'),r.p), solid=r.b.indexOf(decl('moCompSolidBody_c'),r.p);
 const start=r.p;
 const limit=face>=0&&(solid<0||face<solid)?face:solid;
 if(limit<r.p)throw Error('missing first typed named component');
 if(limit===solid){
  const hatch=marked(r,'gcXhatch_c'), curv=marked(r,'gcCurvatureObject_c'),plane=marked(r,'moTransRefPlaneData_c');
  const arr=[];
  for(let a=plane+100;a<hatch-1;a++)if(r.b.readUInt16LE(a)===0x8006&&isVisual(r.b,a))arr.push(a);
  if(arr.length!==3)throw Error('short visual count '+arr.length+' around '+r.p);
  r.visEnd=new Map(arr.map((a,j)=>[a,arr[j+1]??hatch]));
  if(r.p+2!==curv||r.object('part slot')!==null)throw Error('curvature slot');
  inClass(r.object('part curvature'),'gcCurvatureObject_c');
  if(r.p!==plane)throw Error('plane is not next around '+r.p);
  inClass(r.object('part plane'),'moTransRefPlaneData_c');
  const visu=arr.map(v=>{
   if(r.p!==v)throw Error('visual is not next around '+r.p);
   return inClass(r.object('part extra visual'),'moVisualProperties_c');
  });
  inClass(r.object('part hatch'),'gcXhatch_c');
  inClass(r.object('part material'),'moMaterial_c');
  inClass(r.object('part model data'),'uoModelData_c');
  r.visu=visu.map(x=>[x.index,x.at,x.end]);
 }
 none(r,r.p,limit);
 r.p=limit;
 r.configNamedBody=true;
 try{o.named=r.object('part first typed named component');}
 finally{r.configNamedBody=false;}
 r.coverage=[start,limit,face===limit?'face':'body',o.unit.at,o.unit.end];
};
// Read the literal unit declarations before applying the feature-stream class anchors.
const want=new Map(), counts={},out=[];
const add=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const row of JSON.parse(fs.readFileSync(data,'utf8'))){
 const [d,i,code,at,tag,doc,id]=row;
 const a=want.get(d)??[];a.push([d,i,code,at,tag,doc,id]);want.set(d,a);
}
function anchor(b,n){
 const tag=decl(n), at=b.indexOf(tag);
 return at>=0?b.readUInt16LE(at+tag.length):0;
}
for(const dir of ['test files original','test files new','test files online']){
 const folder=p.join(root,dir);
 for(const f of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,f)),id=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!want.has(id))continue;
  const req=want.get(id);
  want.delete(id);add('files');
  const all=P.streams(raw);
  for(const [name,feature] of Object.entries(all)){
   if(!/Config-\d+-ResolvedFeatures$/.test(name))continue;
   const cfg=name.replace(/-ResolvedFeatures$/,''),data=all[cfg];
   if(!data)continue;
   const b=Buffer.from(feature), q=Buffer.from(data);
   const node=anchor(b,'moCommentsFolder_c');
   if(node<0x8003||node>0x8010||!q.subarray(0,14).equals(decl('moPart_c')))continue;
   const relevant=req.filter(x=>x[3]+4<b.length&&b.readUInt16LE(x[3])===x[4]&&b.readUInt16LE(x[3]+2)===x[5]);
   if(!relevant.length)continue;
   if(relevant[0][2]!==11000)throw Error('unexpected save code');
   const Replay=new Reader(q,(node&0x7fff)-2,{});
   Replay.legacy=false;
   Replay.saveCode=11000;
   Replay.checkedPrelude=true;
   let err=null;
   try{Replay.object('configuration root');}catch(e){err=e.message;}
   const component=anchor(b,'moCompFeature_c');
   const independentlyTypedComponent=Replay.classes.get(component&0x7fff)?.name==='moUnitComponent_c';
   if(!independentlyTypedComponent)throw Error('component class is not the feature archive class');
   const X=[];
   for(const slot of new Set(relevant.map(x=>x[5]))){
    const obj=Replay.objects.get(slot);
    const klass=Replay.classes.get(slot);
    const number=relevant.filter(x=>x[5]===slot).length;
    add('references',number);
    add('slots');

    if(obj){
     add('liveObjects',number);
     add('object.'+obj.class,number);
     for(const r of relevant.filter(x=>x[5]===slot)){
      if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')throw Error('copied feature class');
      add('copiedFeatureClassMatched');
     }
    }
    if(klass){add('classSlots',number);add('class.'+klass.name,number);}
    X.push([slot,number,obj?.class??null,obj?.at??null,obj?.end??null,klass?.name??null]);
   }
   const fr=[...Replay.objects.values()].filter(o=>o.class==='moFR_c');
   const ext=[...Replay.objects.values()].filter(o=>o.class==='moExtObject_c');
   const firstUnits=[...Replay.classes].filter(([i])=>i>=8&&i<=43).map(([i,k])=>[i,k.name]);
   const unitChildren=[...Replay.objects].filter(([i,k])=>i>8&&i<=44&&k.class.endsWith('Units_c')).map(([i,k])=>[i,k.class,k.at,k.end]);
   out.push([id,cfg,relevant[0][2],b.readUInt32LE(0),Replay.p,Replay.next,err,q.indexOf(decl('moExtObject_c')),X,Replay.coverage??null,
    ext.map(r=>[r.index,r.at,r.end??null,r.h?.map(x=>[x.index,x.at,x.end])??null,r.config!==undefined?Boolean(r.config):null]),
    fr.map(r=>[r.index,r.at,r.end??null,r.feature??null,r.stamp??null]),Replay.visu??null,firstUnits,unitChildren,component]);

  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
