'use strict';
// EXP-666. Measure a guarded markup-folder footer against indexed archive nodes.
// EXP-642. Walk indexed feature nodes with the checked release widths.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const mode=process.env.FOLDER_CHECK==='cabinet'?7:6;
const [root,maps,index,reader,seedsFile]=process.argv.slice(2).map(x=>p.resolve(x));
const scope=JSON.parse(fs.readFileSync(p.join(__dirname,'scope.json'),'utf8'));
const {Reader,READ,feature}=require('../EXP079/archive.js');
const {readConfig0}=require('../EXP079/config0.js');
{
 const filename=require.resolve('../EXP079/classes.js');
 const source=fs.readFileSync(filename,'utf8');
 const begin='R.sgSketch=(r,o)=>{const n=r.u16();';
 const boundary="  o.x2=r.bytes(30).";
 if(source.split(begin).length!==2||source.split(boundary).length!==2)throw Error('sketch reader points changed');
 const schema=source.replace(begin,"R.sgSketch=(r,o)=>{if(r.countedArrayRead){r.countedArrayRead(o);}else{const n=r.u16();")
   .replace(boundary,'  }'+boundary)
   .replace('r.legacy?374-159:556-159','r.legacy?374-159:r.saveCode===11000?404-159:556-159')
   .replace('o.x6b=r.bytes(r.legacy?10:30)', 'o.x6b=r.bytes(r.originalArray&&r.saveCode===9000?26:r.originalArray&&r.saveCode===10000||r.originProof&&r.saveCode===11000?28:r.legacy?10:30)')
   .replace("o.nc2=r.u32();o.chains=[];","o.nc2=r.u32();if((r.originalArray||r.originProof&&r.saveCode===11000)&&nc!==o.nc2)throw Error('checked contour counts at '+r.p);o.chains=[];");
 const saved={...READ};
 require('node:vm').compileFunction(schema,['require'])(require('node:module').createRequire(filename));
 const sketch=READ.sgSketch, display=READ.moDisplayDistanceDim_c;
 Object.assign(READ,saved);
 READ.sgSketch=sketch;
 READ.moDisplayDistanceDim_c=(r,o)=>r.saveCode===11000?display(r,o):saved.moDisplayDistanceDim_c(r,o);
}

const {streams}=require(p.join(reader,'src/parasolid/partition.js'));
const wanted=new Map(),stat={},stop={},by={},rows=[];
const add=(obj,k,n=1)=>{obj[k]=(obj[k]??0)+n;};
for(const [d,i,rows] of JSON.parse(fs.readFileSync(index,'utf8'))){
 if(!wanted.has(d))wanted.set(d,new Map());
 wanted.get(d).set(i,new Map(rows));
}
const known=READ['@comp'], oldNode=READ['@node'];
function pre(b){
 const out={};
 for(const [name,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
  const a=b.indexOf(name);
  if(a<0||a+name.length+2>b.length)continue;
  const v=b.readUInt16LE(a+name.length);
  if(v&0x8000)out[v&0x7fff]=role;
 }
 return out;
}
function width(c){return c===4400?39:c<=10000?43:c===11000?67:c===12000?75:c<=16000?79:83;}
function patch(r,o){
 const a=r.p,n=width(r.saveCode);
 if(n===39)throw Error('unvalidated 39-byte component archive reader');
 if(a+n>r.b.length||r.b.readUInt16LE(a)!==2)throw Error('component marker mismatch');
 if(n>=67&&!r.b.subarray(a+43,a+59).equals(Buffer.alloc(16,255)))throw Error('component sentinel mismatch');
 const legacy=r.legacy;
 r.legacy=true;
 try{known(r,o);}finally{r.legacy=legacy;}
 if(n>43){
  o.ff=r.bytes(16).toString('hex');
  o.x1=r.bytes(n-59).toString('hex');
 }
}

const original={}, probes={}, details=[],ink=[];
const oldInk=READ.moInkMarkupFolder_c, oldHistory=READ.moHistoryFeatItemData_c;
const historyItems=[],cabinetTails=[];
const simple=['moCommentsFolder_c','moSensorFolder_c','moDocsFolder_c','moEqnFolder_c'];
const folded=[...simple,'moFavoriteFolder_c','moHistoryFolder_c','moSelectionSetFolder_c','moSurfaceBodyFolder_c',
  'moSolidBodyFolder_c','moMaterialFolder_c','moRefPlane_c','moDefaultRefPlnData_c','moDetailCabinet_c'];
for(const k of folded)original[k]=READ[k];
function stringAt(r,a){
 const saved=r.p;
 try{r.p=a;const value=r.str();return [r.p,value];}
 finally{r.p=saved;}
}
const word=(b,p)=>b.readUInt16LE(p), quad=(b,p)=>b.readUInt32LE(p);
const mark=Buffer.from('fffeff','hex'), tailMark=Buffer.from('ffffffff','hex');
function namedCommon(r,o,inline){
 if(inline||r.saveCode<6000||r.saveCode>12000||r.nodeNoState)return oldNode(r,o,inline);
 const b=r.b,start=r.p,code=r.saveCode;
 let opts=[];
 try{
  const [q,name]=stringAt(r,start);
  if(q+14>b.length)return oldNode(r,o,false);
  const id=quad(b,q+8),z=q+12;
  if(id===0xffffffff)return oldNode(r,o,false);
  let spots;
  if(code<10000)spots=[z+10];
  else{const [a]=stringAt(r,z+4);spots=[a+6,a];}
  for(const x of spots){
   if(x+2>b.length)continue;
   const n=word(b,x);
   if(n>1024)continue;
   let k=x+2; const children=[];
   for(let i=0;i<n;i++){
    const tag=word(b,k);k+=2;
    if(tag<0x7fff)children.push(tag?{ref:tag}:null);
    else if(tag===0x7fff&&quad(b,k)<0x80000000){children.push({ref:quad(b,k)});k+=4;}
    else break;
   }
   if(children.length!==n||!b.subarray(k+47,k+50).equals(mark))continue;
   const [t]=stringAt(r,k+47),end=t+56,common=code<10000?4:code===10000?8:12;
   if(end+common>b.length||word(b,t+54)!==2||!b.subarray(t+42,t+46).equals(tailMark))continue;
   if(common===12&&(quad(b,end+4)!==1||quad(b,end+8)>1))continue;
   opts.push({name,id,children,a:quad(b,q),flags:quad(b,q+4),state:quad(b,end+common-4),stop:end+common});
  }
 }catch{}
 if(opts.length!==1)return oldNode(r,o,false);
 const {stop,...node}=opts[0];
 Object.assign(o,node);
 r.p=stop;
}
function applyFolders(){
 READ['@node']=(r,o,inline)=>{
  if(!r.pendingCabinetNode||inline)return namedCommon(r,o,inline);
  r.pendingCabinetNode=false;
  o.name=r.str();o.a=r.u32();o.flags=r.u32();o.id=r.u32();o.b=r.u32();o.comment=r.str();
  o.c=r.u32();o.d=r.u16();
  if(r.u16()!==2||r.targets.get(o.at)!==o.id)throw Error('unverified cabinet child count or owner');
  o.children=[r.object('cabinet initial note'),r.object('cabinet terminal note')];
  if(o.children[0]?.class!=='moNotesAreaFtrFolder_c'||
     !['moNotesAreaFtrFolder_c','moFtrFolder_c'].includes(o.children[1]?.class))
   throw Error('unverified cabinet note classes');
  o.placement=r.bytes(47);o.tailName=r.str();
  o.tail=r.bytes(56);o.unassigned=r.u32();o.state=r.u32();
  if(o.tail.readUInt16LE(54)!==2||o.tail.readUInt32LE(42)!==0xffffffff)throw Error('unverified cabinet node tail');
 };
 for(const k of simple)READ[k]=(r,o)=>{
  feature(r,o);if(r.saveCode>=11000)o.x=r.u32();
 };
 READ.moFavoriteFolder_c=(r,o)=>{
  feature(r,o);const n=r.saveCode<8000?2:r.saveCode<=10000?8:12;
  o.x=r.bytes(n).toString('hex');
 };
 READ.moHistoryFolder_c=(r,o)=>{
  feature(r,o);if(r.saveCode>=11000)o.x=r.u32();
  const n=r.count();o.items=[];for(let j=0;j<n;j++)o.items.push(r.object('history item'));
 };
 READ.moSelectionSetFolder_c=(r,o)=>{
  feature(r,o);if(r.saveCode>=11000)o.x=r.u32();
  const n=r.count();o.items=[];if(!n)o.y=r.u32();
  else for(let j=0;j<n;j++)o.items.push(r.object('selection set'));
 };
 READ.moSurfaceBodyFolder_c=(r,o)=>{
  feature(r,o);o.x=r.bytes(r.saveCode<10000?10:r.saveCode===10000?12:16).toString('hex');
 };
 READ.moSolidBodyFolder_c=(r,o)=>{
  feature(r,o);o.x=r.bytes(r.saveCode<10000?10:r.saveCode===10000?12:16).toString('hex');
  const tag=word(r.b,r.p),next=word(r.b,r.p+2);
  if(tag<0x7fff&&next===0xffff)o.body=r.object('checked body reference');
  else if(tag<0x7fff)throw Error('unverified solid folder end');
 };
 READ.moMaterialFolder_c=(r,o)=>{
  feature(r,o);if(r.saveCode>=11000)o.x0=r.u32();
  o.material=r.str();o.x=r.u32();
 };
 READ.moRefPlane_c=(r,o)=>{
  feature(r,o);o.x=r.bytes(r.saveCode===6000?142:146).toString('hex');
  o.data=r.object('reference plane data');
 };
 READ.moDefaultRefPlnData_c=(r,o)=>{
  o.origin=r.vec();o.normal=r.vec();o.hasRot=r.u8();if(o.hasRot>1)throw Error('default plane rotation marker');
  if(o.hasRot)o.rot=[r.vec(),r.vec(),r.vec()];
  o.v=r.vec();o.display=r.bytes(r.saveCode<=6000?88:r.saveCode<=11000?90:96).toString('hex');
 };
}
function verifyNextAfterRef(r){
 const p=r.p,b=r.b;
 if(p+8>b.length)return null;
 const tag=word(b,p);
 if(tag===65535&&word(b,p+2)===1){
  const n=word(b,p+4);
  if(n<=64&&p+6+n<=b.length){
   const name=b.subarray(p+6,p+6+n).toString('ascii');
   if(['moSurfaceBodyFolder_c','moSolidBodyFolder_c','moEqnFolder_c','moSensorFolder_c'].includes(name))return name;
  }
 }
 return null;
}
function earlierCabinet(r,o){
 r.annotationCabinet=r.saveCode===10000;
 r.pendingCabinetNode=r.annotationCabinet;
 try{feature(r,o);}finally{r.annotationCabinet=false;r.pendingCabinetNode=false;}
 const a=r.p,b=r.b;
 const checked=a+18<=b.length&&word(b,a)===0&&b.readDoubleLE(a+2)===1&&b.readDoubleLE(a+10)===1;
 o.a=r.u16();o.scale=[r.f64(),r.f64()];
 if(r.saveCode===10000&&r.noteCloseProof){
  const at=r.p;
  if(!checked||r.u16())throw Error('unverified code-10000 cabinet base at '+at);
  const last=o.node.children.at(-1);
  if(last?.class==='moFtrFolder_c'){
   const k=r.p, tag=word(b,k), env=r.objects.get(tag);
   if(env?.class!=='moEnvFolder_c'||tag>=r.start)throw Error('unverified cabinet environment ref');
   o.env=r.object('checked cabinet environment');
   r.cabinetEnvRef=[k,tag,r.p,env.at,env.end];
  }
  if(!verifyNextAfterRef(r))throw Error('unverified code-10000 cabinet end at '+r.p);
  const n=word(b,r.p+4), next=r.targets.get(r.p+6+n);
  if(next===undefined)throw Error('unindexed code-10000 cabinet successor');
  return;
 }
 if(checked){
  add(probes,'checkedShortCabinetBase');
  if(r.mode>=7&&r.saveCode===11000){
   const k=r.p;
   function tail(at){
    if(at<0||at+16>b.length||!b.subarray(at,at+6).equals(Buffer.alloc(6)))return null;
    const mark=word(b,at+6),p=at+8;
    if(!mark||mark>=0x7fff||word(b,p)!==65535||word(b,p+2)!==1)return null;
    const n=word(b,p+4);
    if(n>64||p+6+n>b.length)return null;
    const cls=b.subarray(p+6,p+6+n).toString('ascii');
    if(cls!=='moSolidBodyFolder_c'||!r.targets.has(p+6+n))return null;
    return [mark,p+6+n];
   }
   if(tail(k)){
    const shifted=[-2,2].filter(j=>tail(k+j)).length;
    const [mark,next]=tail(k);
    o.extra=r.bytes(8);
    r.cabinetChecks.push([o,k,mark,next,shifted]);
   }
  }
 }
 else{
  add(probes,'retainedEarlierCabinetTail');
  if(!r.legacy)o.x=r.bytes(10).toString('hex');
 }
}
function newInk(r,o){
 oldInk(r,o);
 if(r.saveCode<12000)return;
 const p=r.p,b=r.b;
 function anchor(at){
  if(at<0||at+10>b.length)return null;
  const k=word(b,at);
  if(!k||k>=0x7fff||word(b,at+2)!==65535||word(b,at+4)!==1)return null;
  const n=word(b,at+6), tail=at+8+n;
  if(n>64||tail+5>b.length||!r.targets.has(tail))return null;
  const name=b.subarray(at+8,tail).toString('ascii');
  if(!['moSolidBodyFolder_c','moEqnFolder_c','moSurfaceBodyFolder_c'].includes(name))return null;
  return {k,name,tail};
 }
 const a=anchor(p);
 if(!a)return;
 const shifted=[-2,2].filter(j=>anchor(p+j)).length;
 o.inkUnknown=r.u16();
 r.inkChecks.push([o,p,a.k,a.name,a.tail,r.start,r.next,shifted]);
}
function checkedHistory(r,o){
 const p=r.p,b=r.b;
 if(r.saveCode<6000||r.saveCode>=10000||p+22>b.length)return oldHistory(r,o);
 const marker=b.subarray(p,p+18);
 function isComp(a){
  if(a+6>b.length)return false;
  const tag=word(b,a);
  if(tag===65535){
   const n=word(b,a+4);
   return word(b,a+2)===1&&n===15&&b.subarray(a+6,a+6+n).toString('ascii')==='moCompFeature_c';
  }
  return tag>=0x8000&&r.classes.get(tag&0x7fff)?.name==='moCompFeature_c';
 }
 if(!marker.equals(Buffer.from('00000100000000000040ffffffff00000000','hex'))||!isComp(p+18))return oldHistory(r,o);
 const shifted=[-2,2,4].filter(x=>isComp(p+18+x)).length;
 o.raw=r.bytes(18);
 const obj=r.object('history feature');
 o.comp=obj;
 if(obj?.class!=='moCompFeature_c')throw Error('short history item owner is not a feature reference');
 r.historyChecks.push([o.at,p,p+18,obj.at,obj.feature,shifted]);
}
function restore(){
 READ['@node']=oldNode;
 READ.moInkMarkupFolder_c=oldInk;
 READ.moHistoryFeatItemData_c=oldHistory;
 for(const k of folded)READ[k]=original[k];
}
function reason(e){
 if(!e)return 'reached count';
 const s=String(e.message);
 for(const re of [/no reader for [A-Za-z_][A-Za-z_0-9]*/,/unknown class index/,/truncated/,/component marker mismatch/,/component sentinel mismatch/,
                  /unvalidated 39-byte component archive reader/,/configuration0 incomplete/,/top level reference/,/bad class name/,/string length/,/no .* after/]){
  const v=s.match(re);if(v)return v[0].replace(/ after.*/,'');
 }
 return e instanceof RangeError?'range error':'reader assertion';
}
const originData=new Map();
for(const r of scope.origins)originData.set(r[0].slice(0,8)+'|'+r[1],r);
const baseOrigin=READ.moOriginProfileFeature_c,baseSketch=READ.sgSketch,pointHandle=READ.sgPointHandle;
function checkedU16(r,p){return r.b.readUInt16LE(p);}
function noOriginObject(r,a,z){
 for(let j=a;j+2<=z;j++){
  const t=checkedU16(r,j);
  const name=t>=0x8000&&t<0xffff?r.classes.get(t&0x7fff)?.name:null;
  if(t===0xffff&&j+7<z&&checkedU16(r,j+2)<=9&&checkedU16(r,j+4)<65&&
     /^[A-Za-z_][A-Za-z0-9_]+$/.test(r.b.subarray(j+6,j+6+checkedU16(r,j+4)).toString('ascii')))
   throw Error('unknown origin literal class at '+j);
  if(name||t===0x7fff)throw Error('unknown origin short class '+name+' at '+j);
 }
}
READ.sgSketch=(r,o)=>{
 if(!r.checkedOrigin)return baseSketch(r,o);
 const w=r.checkedOrigin;
 const a=r.p,b=r.b,ref=w[7];
 const code=r.saveCode;
 const xy=a+(code<=10000?72:80);
 if(o.at!==w[4]||a!==w[5]||xy!==w[6]||b.readUInt16LE(a)!==1||b.readUInt32LE(a+10)!==1||
    b.readDoubleLE(xy)!==0||b.readDoubleLE(xy+8)!==0||b.readUInt16LE(xy+18)||
    b.subarray(xy+20,xy+26).some(Boolean)||b.readInt32LE(xy+26)!==-2)
  throw Error('origin point mismatch at '+a);
 const tag=Buffer.from('ffff01000d007367506f696e7448616e646c65','hex');
 const first=b.indexOf(tag,xy+30);
 if(first<xy+30||first>ref-30)throw Error('missing typed origin handle at '+r.p);
 noOriginObject(r,a,first);
 r.p=first;
 const old=r.legacy;
 r.legacy=code<=10000;
 try{o.point=r.object('origin point handle');}finally{r.legacy=old;}
 if(o.point?.class!=='sgPointHandle')throw Error('wrong origin typed handle');
 o.lists=[];
 for(let j=0;j<8;j++){
  let next=ref;
  for(let p=r.p;p<ref-1;p++){
   const v=checkedU16(r,p);
   const cls=v>=0x8000&&v<0xffff?r.classes.get(v&0x7fff)?.name:null;
   if(cls==='suObList'||cls==='@oblist'){next=p;break;}
  }
  noOriginObject(r,r.p,next);
  r.p=next;
  if(next===ref)break;
  const q=r.object('origin sketch empty auxiliary list');
  if(!['suObList','@oblist'].includes(q?.class)||q.items.length)
   throw Error('nonempty origin auxiliary list at '+next);
  o.lists.push(q);
 }
 if(r.p!==ref)throw Error('origin plane allocation boundary');
 o.plane=r.object('origin named plane');
 if(o.plane?.class!=='moCompRefPlane_c'||o.plane.feature!==w[12]||r.p>w[9])
  throw Error('origin plane identity '+o.plane?.feature+' at '+r.p);
 // The saved placement itself has an independent LWDATA comparison.
 noOriginObject(r,r.p,w[9]);
 r.p=w[9];
};
READ.moOriginProfileFeature_c=(r,o)=>{
 if(!r.originReplay)return baseOrigin(r,o);
 const w=r.originReplay;
 if(o.at!==w[3])return baseOrigin(r,o);
 feature(r,o);
 if(o.node?.id!==(r.cabinetEnvRef?6:5)||r.targets.get(o.node.at)!==o.node.id||r.p+10!==w[4])throw Error('origin feature node identity at '+r.p);
 r.bytes(10);
 r.checkedOrigin=w;
 try{o.sketch=r.object('checked original origin sketch');}finally{r.checkedOrigin=null;}
 if(o.sketch?.class!=='sgSketch'||r.p!==w[9])throw Error('origin sketch end');
 const p=r.p;
 if(r.i32()!==-7||r.u32()||r.u32()!==w[11]||r.bytes(8).some(Boolean)||r.p!==w[10])
  throw Error('origin footer at '+p);
 if(r.targets.get(o.node.at)!==o.node.id)throw Error('origin feature index disagreement');
 r.originProof=[o.at,o.node.index,o.sketch.index,o.sketch.point.index,o.sketch.lists.map(q=>q.index),o.sketch.plane.index,p,r.p,r.next];
};
const objectNode=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{
 if(!r.designNodeDepth)return objectNode(r,o);
 o.name=r.str();o.a=r.u32();o.flags=r.u32();o.id=r.u32();o.b=r.u32();
 r.bytes(6);
 const count=r.u16();
 if(count>1)throw Error('unexpected design child count');
 o.children=[];
 for(let j=0;j<count;j++){
  const ch=r.object('checked design table child');
  if(ch?.class!=='moDesignTableFeature_c')throw Error('unverified design folder child');
  o.children.push(ch);
 }
 r.bytes(47);
 const at=r.p;
 if(!r.b.subarray(at,at+3).equals(Buffer.from([255,254,255])))throw Error('design node tail string at '+at);
 o.tailName=r.str();
 const z=r.bytes(56);
 if(z.readUInt16LE(54)!==2||z.readUInt32LE(42)!==0xffffffff)throw Error('design node tail words');
 o.state=r.u32();
};
READ.moDesignTableFeature_c=(r,o)=>{
 if(!r.designNodeDepth)throw Error('design table outside checked folder');
 o.node=r.object('checked design table node');
 if(o.node?.class!=='moNodeName_c'||o.node.children.length||o.node.id===0xffffffff)throw Error('design table child node');
};
READ.moConfigTableFolder_c=(r,o)=>{
 if(!r.originProof||r.saveCode!==9000)throw Error('unsupported configuration table folder');
 const a=r.p;
 r.designNodeDepth=true;
 try{o.node=r.object('checked design folder node');}finally{r.designNodeDepth=false;}
 if(o.node?.class!=='moNodeName_c'||o.node.id===0xffffffff)throw Error('design folder node');
 const end=r.p,b=r.b, marker=Buffer.from('ffff010012006d6f50726f66696c65466561747572655f63','hex');
 if(!b.subarray(end,end+marker.length).equals(marker))throw Error('configuration folder successor at '+end);
 const tag=b.readUInt16LE(end+marker.length);
 if(r.classes.get(tag&0x7fff)?.name!=='moNodeName_c')throw Error('configuration folder successor node class');
 r.designProof=[o.at,a,o.node.index,o.node.id,o.node.children.map(q=>[q.index,q.at,q.end,q.node.id]),end,r.next];
};
const lightweight=new Map();
const equal=(a,b)=>a.length===b.length&&Math.hypot(...a.map((x,j)=>x-b[j]))<=1e-12;
READ.moRefPlnData_c=(r,o)=>{
 if(!r.originProof||r.saveCode!==11000||!r.lightweightPlanes)throw Error('unverified ref plane data context');
 const owner=[...r.objects.values()].filter(x=>!x.end&&x.class==='moRefPlane_c').at(-1);
 const P=r.lightweightPlanes[owner?.node?.id];
 if(!P)throw Error('reference plane has no checked independent pose');
 const a=r.p;
 o.origin=r.vec();o.normal=r.vec();const f=r.u8();
 if(f>1)throw Error('reference plane rotation flag');
 o.rotation=f?[...r.vec(),...r.vec(),...r.vec()]:[1,0,0,0,1,0,0,0,1];
 o.vector=r.vec();
 if(!equal(o.origin,P[0])||!equal(o.normal,P[1])||!equal(o.rotation,P[2])||!equal(o.vector,P[3]))
  throw Error('reference plane differs from independent pose at '+a);
 const end=r.p+66;
 noOriginObject(r,r.p,end);
 o.tail=r.bytes(66);
 r.refPlaneProof??=[];
 r.refPlaneProof.push([o.at,a,owner.node.id,f,end,o.index]);
};
const pointsByArchive=new Map();
for(const [d,i,at,w] of scope.arrays)
 pointsByArchive.set(d+'|'+i,[at,w]);
const knownSketch=READ.sgSketch;
function countedArrays(r,o,w){
 const [a,z,pts,lines,arcs]=w;
 if(r.p!==a||r.u16()!==pts.length||r.u16()!==0)throw Error('counted sketch header');
 function row(s){
  const [kind,a,z,wh,tail,handles]=s;
  if(r.p!==a)throw Error('counted entity start at '+r.p);
  const ptr=a+(kind==='p'?45:43);
  r.p=ptr;
  r.expectedExternalTail=tail;
  let ext;
  try{ext=r.object('counted entity external ref');}finally{r.expectedExternalTail=null;}
  if(r.p!==tail)throw Error('counted entity external ref width at '+r.p+' expected '+tail);
  if(kind==='p'){
   const x=r.b.readDoubleLE(wh+2),y=r.b.readDoubleLE(wh+10);
   const id=r.b.readUInt32LE(a+6),uses=r.b.readUInt16LE(wh+20);
   const coords=[x,y];
   if(coords.some(q=>!Number.isFinite(q))||uses>65535)throw Error('counted sketch point data');
   r.p=wh+22;
   const hs=[r.object('checked point handle 1'),r.object('checked point handle 2')];
   const live=hs.filter(k=>k?.class).map(k=>k.id);
   if(live.join(',')!==handles.join(','))throw Error('point handles differ from counted array');
   if(r.p+42!==z||r.b.readInt32LE(r.p+2)!==-2)throw Error('counted point footer');
   r.p=z;
   return {id,x,y,ext,h:hs,uses};
  }
  const left=r.b.readUInt16LE(wh),right=r.b.readUInt16LE(wh+2);
  if(left>=pts.length||right>=pts.length||r.b.readDoubleLE(wh+8)!==-1)throw Error('counted segment endpoints');
  r.p=z;
  return {s:left,e:right,ext};
 }
 o.points=pts.map(row);
 const lineCount=r.u16(),lineWord=r.u32();
 if(lineCount!==lines.length)throw Error('counted sketch line count');
 o.lines={x:lineWord,items:lines.map(row)};
 if(r.bytes(6).some(Boolean))throw Error('counted line footer');
 if(arcs.length)throw Error('unchecked original arc records');
 const arcCount=r.u16(),arcWord=r.u32();
 if(arcCount)throw Error('counted sketch arc count');
 o.arcs={x:arcWord,items:[]};
 if(r.p!==z)throw Error('counted sketch array end');
 r.arrayProof=[o.at,a,z,pts.length,lines.length,arcs.length,r.next];
}
READ.sgSketch=(r,o)=>{
 const h=r.originalArray;
 if(!r.originProof||!h||h[0]!==o.at)return knownSketch(r,o);
 r.countedArrayRead=x=>countedArrays(r,x,h[1]);
 try{return knownSketch(r,o);}finally{r.countedArrayRead=null;}
};
const beforeSketchRef=READ.moSketchExtRef_w;
READ.moSketchExtRef_w=(r,o)=>{
 if(!r.expectedExternalTail||r.saveCode>10000)return beforeSketchRef(r,o);
 o.ent=r.object('counted external entity');
 if(o.ent?.class!=='moCompSketchEntHandle_c')throw Error('unchecked counted external entity');
 const start=r.p,end=r.expectedExternalTail,possible=[];
 for(let p=start+28;p+4<=end;p++){
  if(!r.b.subarray(p,p+3).equals(Buffer.from([255,254,255])))continue;
  const saved=r.p;
  r.p=p;
  try{
   const value=r.str();
   if(r.p===end&&value.length>0)possible.push([p,value.length]);
  }catch{}
  finally{r.p=saved;}
 }
 if(possible.length!==1)throw Error('external name boundary at '+start+' wanted '+end+' choices '+possible.length+
  ' '+r.b.subarray(start,end).toString('hex'));
 const [name,size]=possible[0];
 noOriginObject(r,start,name);
 o.tail=r.bytes(name-start);
 o.label=r.str();
 if(r.p!==end||o.label.length!==size)throw Error('external entity name end');
 r.countedExternals??=[];
 r.countedExternals.push([o.at,o.ent.index,o.ent.feature,o.ent.stamp,o.ent.handle?.index??null,o.ent.handle?.id??null,start,name,end]);
};
const earlierSketchDimHandle=READ.moSkDimHandleValG2_c;
const earlierDisplayDistance=READ.moDisplayDistanceDim_c;
READ.moSkDimHandleValG2_c=(r,o)=>{
 if(!r.readCheckedDisplay)return earlierSketchDimHandle(r,o);
 const a=r.p;
 o.header=r.bytes(r.saveCode<=10000?67:91);
 const t=r.p;
 o.sketch=r.object('checked display sketch backref');
 const owner=r.objects.get(o.sketch?.ref);
 if(owner!==r.currentSketch||owner?.class!=='sgSketch'||owner.at>=o.at)throw Error('display sketch back-reference at '+t);
 r.displaySketchProof??=[];
 r.displaySketchProof.push([o.at,a,t,o.sketch.ref,owner.at,r.p]);
};
const currentSketchReader=READ.sgSketch;
READ.sgSketch=(r,o)=>{
 const k=r.currentSketch;
 r.currentSketch=o;
 try{return currentSketchReader(r,o);}finally{r.currentSketch=k;}
};
READ.moDisplayDistanceDim_c=(r,o)=>{
 if(!r.originProof||!r.currentSketch||![9000,10000,11000].includes(r.saveCode))return earlierDisplayDistance(r,o);
 const a=r.p;
 o.header=r.bytes(151);
 const n=r.u32();
 if(n>16)throw Error('unverified annotation view count');
 o.views=Array.from({length:n},()=>r.u32());
 o.opaque=r.bytes(r.saveCode<=10000?241:245);
 const h=r.p;
 r.readCheckedDisplay=true;
 try{o.handle=r.object('checked sketch display dimension handle');}finally{r.readCheckedDisplay=false;}
 if(o.handle?.class!=='moSkDimHandleValG2_c')throw Error('unverified legacy sketch display handle at '+h);
 const p=r.p, fav=r.skipToObject('moFavoriteHandle_c',Buffer.from('00000000ffffffff','hex'));
 o.placement=fav;
 const g=r.p;
 o.favorite=r.object('checked sketch display favorite');
 if(o.favorite?.class!=='moFavoriteHandle_c'||o.favorite.a!==0||o.favorite.b!==-1)throw Error('unverified sketch display favorite at '+g);
 const f=r.p;
 o.tail=r.bytes(r.saveCode===9000?416:r.saveCode===10000?420:424);
 r.sequentialDisplays??=[];
 r.sequentialDisplays.push([o.at,a,n,h,p,g,f,r.p]);
};
const earlierPointDist=READ.sgPntPntDist;
const earlierDimNode=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{
 if(!r.checkedDimName)return earlierDimNode(r,o);
 o.name=r.str();
 const q=r.bytes(r.saveCode===10000?22:18);
 o.id=q.readUInt32LE(8);
 if(o.id!==0xffffffff||!/^(?:[A-Za-z]|#[A-Za-z])[0-9]+$/.test(o.name))throw Error('checked sketch dimension name '+o.name+' id '+o.id);
};
function replayPointDist(r,o,kind,old){
 if(!r.originalArray||r.saveCode>10000)return old(r,o);
 o.a=r.u32();
 if(o.a!==0)throw Error('sketch dimension base marker');
 r.checkedDimName=true;
 try{o.param=r.object('checked sketch dimension value');}
 finally{r.checkedDimName=false;}
 if(o.param?.class!=='moLengthParameter_c'||!Number.isFinite(o.param.value))throw Error('checked sketch distance parameter');
 o.opaque=r.bytes(r.saveCode===10000?23:21);
 o.type=r.u32();
 const count=r.u16(), flag=r.u16();
 if(o.type===0||o.type>100||count!==2||flag>1)throw Error('checked sketch distance handle layout');
 r.bytes(r.saveCode===10000?4:6);
 o.handles=[r.object('checked sketch distance start'),r.object('checked sketch distance end')];
 const h=o.handles.map(q=>q?.ref?r.objects.get(q.ref):q);
 if(h.some(q=>q?.class!=='sgPointHandle'))throw Error('unchecked two-point distance handle');
 const z=r.p;
 const w=r.originalArray[1][2];
 const XY=h.map(q=>{
  if(q.id>=w.length)throw Error('checked distance point slot');
  const p=w[q.id][3]+2;
  return [r.b.readDoubleLE(p),r.b.readDoubleLE(p+8)];
 });
 const axis=kind.includes('Hor')?0:kind.includes('Vert')?1:null;
 const dist=axis===null?Math.hypot(XY[0][0]-XY[1][0],XY[0][1]-XY[1][1]):Math.abs(XY[0][axis]-XY[1][axis]);
 r.oldDimProof??=[];
 r.oldDimProof.push([o.at,z,o.param.node.id,o.type,flag,h.map(q=>q.id),dist,o.param.value,Math.abs(dist-o.param.value)<=1e-9,o.param.node.name,kind,[...r.classes.values()].find(q=>q.name===kind)?.index??null]);
 o.tail=r.bytes(34);
}
for(const n of ['sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist']){
 const old=READ[n]??earlierPointDist;
 READ[n]=(r,o)=>replayPointDist(r,o,n,old);
}
const earlierProfile=READ.moProfileFeature_c;
const literalExtrusion=Buffer.from('ffff01000d006d6f457874727573696f6e5f63','hex');
READ.moProfileFeature_c=(r,o)=>{
 if(!r.originalArray||![9000,10000].includes(r.saveCode)||r.usedCheckedProfile)return earlierProfile(r,o);
 feature(r,o);
 o.x=r.bytes(10);
 if(r.p!==r.originalArray[0])throw Error('original profile does not reach the checked sketch');
 o.sketch=r.object('counted original profile');
 const a=r.p;
 const w=[r.i32(),r.u32(),r.u32(),r.u16()];
 o.unknownSlot=r.object('original profile footer slot');
 const tail=r.u32();
 if(w[0]!==-1||w[1]||w[2]<102||w[2]>120||w[3]!==1||o.unknownSlot||tail||
    !r.b.subarray(r.p,r.p+literalExtrusion.length).equals(literalExtrusion))throw Error('original profile footer at '+a);
 const tagAt=r.p+literalExtrusion.length, tag=r.b.readUInt16LE(tagAt),cls=r.classes.get(tag&0x7fff);
 if(tag<0x8000||cls?.name!=='moNodeName_c'||!r.targets.has(tagAt))throw Error('unchecked next extrusion owner');
 r.checkedOriginalProfile=[o.at,o.node.id,o.sketch.at,a,r.p,r.targets.get(tagAt),w[2],r.next];
 r.usedCheckedProfile=true;
};
const previousDocument=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(!r.checkedOriginalProfile||![9000,10000].includes(r.saveCode))return previousDocument(r,o);
 o.h=[r.object('legacy chooser ext path'),r.object('legacy chooser ext document')];
 if(o.h.some(q=>(q?.ref?r.objects.get(q.ref):q)?.class!=='moCStringHandle_c'))throw Error('unchecked chooser document references');
 o.flag=r.u8();
 if(![2,3].includes(o.flag)||r.u16())throw Error('unchecked chooser document header');
 o.stamp=r.u32();
 const wide=()=>{
  if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from([255,254,255])))throw Error('expected legacy chooser document CString');
  return r.str();
 };
 o.inline=r.saveCode===10000?[wide(),wide()]:[wide()];
 o.packed=r.bytes(17);
 o.config=wide();
 o.tail=r.bytes(12);
};
const previousBox=READ.moBBoxCenterData_c;
READ.moBBoxCenterData_c=(r,o)=>{
 if(!r.checkedOriginalProfile||r.saveCode!==9000)return previousBox(r,o);
 o.a=r.u32();o.center=r.vec();o.diagonal=r.f64();o.words=[r.u32(),r.u32()];
 const n=r.u16();
 if(o.a!==1||n>1||!Number.isFinite(o.diagonal))throw Error('unchecked old chooser box framing');
 o.list=Array.from({length:n},()=>r.u32());
 if(r.u32())throw Error('nonzero chooser box trailer');
 if(r.b.subarray(r.p,r.p+3).equals(Buffer.from([255,254,255]))){o.label=r.str();o.tail=r.bytes(6);}
 o.owner=r.object('legacy chooser box owner');
 const owner=o.owner?.ref?r.objects.get(o.owner.ref):o.owner;
 r.legacyChooserBoxes??=[];
 r.legacyChooserBoxes.push([o.at,r.p,o.center,o.diagonal,owner?.class??null,owner?.index??null,owner?.node?.id??null]);
};
const previousChooser=READ.moPerBodyChooserData_c;
READ.moPerBodyChooserData_c=(r,o)=>{
 if(!r.checkedOriginalProfile||r.saveCode!==9000)return previousChooser(r,o);
 const old=r.legacy;
 r.legacy=true;
 try{previousChooser(r,o);}finally{r.legacy=old;}
 if(r.repChains){
  r.legacyChooserGroups??=[];
  r.legacyChooserGroups.push([o.at,r.p,o.faces.map(x=>[x?.class??null,x?.at??null,x?.end??null,x?.kind??null,x?.chains?.map(v=>v.map(y=>y?.class??null))??null])]);
  return;
 }
 const row=[];
 for(const face of o.faces){
  if(face?.class!=='moFaceRef_c'||face.kind!==6||face.reps?.length!==1)throw Error('unchecked short chooser face');
  const cap=face.reps[0];
  if(cap?.class!=='moEndFaceSurfIdRep_c')throw Error('unchecked chooser cap');
  const sides=[];
  for(let h=cap.child;h;h=h.child){
   if(h.class!=='moFromSktEntSurfIdRep_c'||sides.length>=4)throw Error('unchecked choice side');
   sides.push([h.entity,h.fr.feature]);
  }
  if(sides.length!==4||sides.some(q=>q[1]!==cap.fr.feature))throw Error('unchecked cap-side feature agreement');
  row.push([face.at,face.end,cap.endIndex,cap.fr.feature,sides,cap.fr.ext?.config??null]);
 }
 if(row.length!==2||row[0][2]!==0||row[1][2]!==1||row.some(q=>q[3]!==r.checkedOriginalProfile[5]))
  throw Error('unchecked two-cap chooser roles '+JSON.stringify(row.map(v=>v.slice(2,4))));
 r.legacyChooserProof??=[];
 r.legacyChooserProof.push([o.at,r.p,row]);
};
const oldExtrusion=READ.moExtrusion_c;
const fromLiteral=Buffer.from('ffff01000f006d6f46726f6d456e64537065635f63','hex');
READ.moExtrusion_c=(r,o)=>{
 oldExtrusion(r,o);
 if(r.saveCode!==9000||r.checkedOriginalProfile?.[4]!==o.at||o.from?.class)return;
 const start=r.p,z=start+24;
 if(!r.b.subarray(z,z+fromLiteral.length).equals(fromLiteral))throw Error('checked legacy from extent unavailable');
 const t=r.b.subarray(start,z);
 if(t[16]!==1||t.some((x,j)=>x!==Number(j===16)))throw Error('unverified legacy extrusion trailer');
 const markerEnd=z+fromLiteral.length+32;
 const candidate=r.b.readUInt16LE(markerEnd);
 const bytes=candidate===65535?r.b.readUInt16LE(markerEnd+4)+6:2;
 const next=r.targets.get(markerEnd+bytes);
 const nextCL=candidate===65535?r.b.subarray(markerEnd+6,markerEnd+bytes).toString('ascii'):r.classes.get(candidate&0x7fff)?.name;
 if(!next||!['moProfileFeature_c','Fillet_c'].includes(nextCL))throw Error('unchecked legacy extrusion successor');
 o.unassignedTrailer=r.bytes(24);
 o.from=r.object('checked legacy extrusion from specification');
 if(o.from?.class!=='moFromEndSpec_c'||r.p!==markerEnd)throw Error('legacy from specification extent');
 r.closedFirstExtrusion=[o.at,o.node.id,start,z,r.p,nextCL,next,r.next];
};
const oldNote=READ.moNotesAreaFtrFolder_c;
READ.moNotesAreaFtrFolder_c=(r,o)=>{
 if(!r.annotationCabinet)return oldNote(r,o);
 feature(r,o);
 const x=r.p,t=r.b.readUInt16LE(x);
 if(!/___EndTag___$/.test(o.name)){
  const c=r.classes.get(t&0x7fff)?.name;
  const openShort=t>=0x8000&&c==='moNotesAreaFtrFolder_c'&&
    r.classes.get(r.b.readUInt16LE(x+2)&0x7fff)?.name==='moNodeName_c';
  const endLiteral=Buffer.from('ffff01000d006d6f467472466f6c6465725f63','hex');
  const openLiteral=r.b.subarray(x,x+endLiteral.length).equals(endLiteral)&&
    r.classes.get(r.b.readUInt16LE(x+endLiteral.length)&0x7fff)?.name==='moNodeName_c'&&
    r.targets.has(x+endLiteral.length);
  if(!openShort&&!openLiteral)
   throw Error('unverified cabinet second note at '+x);
  r.noteOpen=o;
  return;
 }
 o.open=r.object('checked cabinet opening note');
 o.settings=r.bytes(o.class==='moFtrFolder_c'?20:24);
 o.self=r.object('checked cabinet closing note');
 r.noteCloseProof=[r.noteOpen?.index??null,o.open?.ref??null,o.index,o.self?.ref??null,o.at,x,r.p];
 if(o.open?.ref!==r.noteOpen?.index||o.self?.ref!==o.index)throw Error('unverified cabinet note references at '+r.p);
};
READ.moFtrFolder_c=(r,o)=>{
 if(!r.annotationCabinet)throw Error('unchecked feature-folder class '+o.at);
 READ.moNotesAreaFtrFolder_c(r,o);
 if(!o.open||!o.self||r.targets.get(o.node.at)!==o.node.id)
  throw Error('unverified literal closing note');
};
const oldObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 this.activeStack??=[];
 const at=this.p,t=at+2<=this.b.length?this.b.readUInt16LE(at):0;
 this.activeStack.push([at,where??null,t,this.classes.get(t&0x7fff)?.name??this.pre[t&0x7fff]??null]);
 try{return oldObject.call(this,where);}
 catch(e){this.lastStack??=this.activeStack.slice();throw e;}
 finally{this.activeStack.pop();}
};
function inspectStop(r,tops,reason){
 if(!r||!reason)return null;
 const b=r.b, p=r.p, prior=tops.at(-1)?.end??Math.max(0,p-200), low=Math.max(0,Math.min(p,prior)-40), high=Math.min(b.length-10,p+1200);
 const seen=[];
 for(let a=low;a<high;a++){
  const t=b.readUInt16LE(a), cls=r.classes.get(t&0x7fff)?.name??r.pre[t&0x7fff];
  if(t===65535){
   const n=b.readUInt16LE(a+4), name=b.subarray(a+6,a+6+n).toString('ascii');
   if(n>=4&&n<=60&&b.readUInt16LE(a+2)<=5&&/^[A-Za-z_][A-Za-z0-9_]+$/.test(name))
    seen.push([a,name,'literal']);
  }else if(t>=0x8000&&cls&&/Plane|Pln|Sketch|Profile|@node|moNode/.test(cls))
    seen.push([a,cls,'short',t&0x7fff]);
 }
 return [r.lastStack??null,seen,[...r.objects.values()].filter(x=>x.at>=low&&x.at<=high).map(x=>[x.class,x.index,x.at,x.end,x.id??x.node?.id??null]),b.subarray(p-30,p+40).toString('hex')];
}
function walk(b,c0,c,targets,changed,part,stream){
 const legacy=b.readUInt16LE(2)===65535;
 const unitComp=READ.moUnitComponent_c;
 let r,e,tops=[];
 READ['@comp']=known;
 try{
  const previous=legacy&&c0?readConfig0(Buffer.from(c0)):null;
  if(legacy&&!previous?.end)throw Error('configuration0 incomplete');
  r=new Reader(b,legacy?previous.next:b.readUInt32LE(0),pre(b));
  if(changed===8){
   if(!activeSeed||activeSeed[2]!==r.start)throw Error('missing exact configuration seed');
   r.originReplay=originData.get(part+'|'+stream)??null;
   r.lightweightPlanes=lightweight.get(part+'|'+stream)??null;
   r.originalArray=pointsByArchive.get(part+'|'+stream)??null;
   r.classes=new Map(activeSeed[3].map(([id,name,schema])=>[id,{name,schema,index:id}]));
   r.objects=new Map(activeSeed[4].map(([id,name,at,end,feature])=>[id,{class:name,index:id,at,end,id:feature}]));
  }
  r.saveCode=c;r.legacy=legacy;r.p=legacy?0:4;r.targets=targets;r.mode=changed;r.inkChecks=[];r.historyChecks=[];r.cabinetChecks=[];
  if(changed)READ['@comp']=patch;
  if(changed===8)READ.moUnitComponent_c=(x,o)=>READ['@comp'](x,o);
  if(changed>=2&&c>=6000&&c<=12000)applyFolders();
  if(changed>=3&&c>=5000&&c<=11000)READ.moDetailCabinet_c=earlierCabinet;
  if(changed>=5)READ.moInkMarkupFolder_c=newInk;
  if(changed>=6)READ.moHistoryFeatItemData_c=checkedHistory;
  const n=r.count();
  if(n>b.length/2)throw Error('top count');
  for(let j=0;j<n;j++){
   const o=r.object('top');
   if(o&&!o.class){
    const prior=r.objects.get(o.ref);
    const next=verifyNextAfterRef(r);
    if(changed<4||c<5000||c>11000||!prior?.end||!next)throw Error('top level reference');
    add(probes,'closedEarlierRefThenKnownFolder');
    add(probes,'earlierRefClass.'+prior.class);
    details.push([c,r.p,next,prior.class]);
   }
   tops.push(o);
  }
 }catch(err){e=err;}finally{READ['@comp']=known;READ.moUnitComponent_c=unitComp;restore();}
 let agree=0,disagree=0;
 for(const x of tops){
  if(!x?.end||!x.node)continue;
  if(!targets.has(x.node.at))continue;
  if(targets.get(x.node.at)===x.node.id)agree++;
  else disagree++;
 }
 if(changed===5&&r)for(const [o,p,k,name,tail,start,next,shifted] of r.inkChecks){
   const ref=r.objects.get(k), classAt=r.classes.get(k);
   const i=tops.indexOf(o);
   ink.push([part,stream,c,p,k,start,next,name,tail,ref?.class??null,ref?.at??null,classAt?.name??null,
             tops[i+1]?.class??null,tops[i+1]?.node?.id??null,r.targets.get(tail),Boolean(e),shifted]);
 }
 if(changed===6&&r)for(const row of r.historyChecks){
   historyItems.push([part,stream,c,row,[...targets.values()].includes(row[4]),Boolean(e)]);
 }
 if(changed===7&&r)for(const [o,k,mark,next,shifted] of r.cabinetChecks){
   const j=tops.indexOf(o),s=tops[j+1], ref=r.objects.get(mark);
   cabinetTails.push([part,stream,c,k,mark,next,shifted,s?.class??null,s?.node?.id??null,
                      r.targets.get(next),Boolean(e),ref?.class??null,r.start]);
 }
 return {agree,disagree,topCount:tops.length,lastClass:tops.at(-1)?.class??null,firstStopped:r?.p??null,cursor:tops.filter(x=>x?.end).at(-1)?.end??0,full:!e&&Boolean(r)&&(b.length-r.p===0||b.length-r.p===2&&b.readUInt16LE(r.p)===0),stop:reason(e),error:e?.message??null,
  diagnostic:changed===8?inspectStop(r,tops,e):null,originProof:r?.originProof??null,designProof:r?.designProof??null,refPlaneProof:r?.refPlaneProof??null,arrayProof:r?.arrayProof??null,externalProof:r?.countedExternals??null,oldDimProof:r?.oldDimProof??null,displaySketchProof:r?.displaySketchProof??null,sequentialDisplays:r?.sequentialDisplays??null,checkedOriginalProfile:r?.checkedOriginalProfile??null,legacyChooserBoxes:r?.legacyChooserBoxes??null,legacyChooserProof:r?.legacyChooserProof??null,legacyChooserGroups:r?.legacyChooserGroups??null,closedFirstExtrusion:r?.closedFirstExtrusion??null,noteCloseProof:r?.noteCloseProof??null,cabinetEnvRef:r?.cabinetEnvRef??null,typedTargets:[...(r?.objects??[])].filter(([i,o])=>i>=r.start&&o.end&&['moExtObject_c','moFR_c'].includes(o.class)).map(([i,o])=>[i,o.class,o.at,o.end])};
}
const seeds=new Map();
for(const r of JSON.parse(fs.readFileSync(seedsFile,'utf8')).rows){
 if(r[2]===10000&&r[6]===null&&r[27]&&r[3]===r[5])
  seeds.set(r[0]+'|'+r[1],[r[0],r[1],r[3],r.at(-2),r.at(-1)]);
}
let activeSeed=null;
const seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const base=p.join(root,folder);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(base,rel)),sha=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(sha)||!wanted.has(sha))continue;seen.add(sha);
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const all=streams(bytes),c=map.version, m=by[c]??={};
  for(const s of map.streams){
   const targets=wanted.get(sha).get(s.id);
   if(!targets||s.type!=='Config-N-ResolvedFeatures')continue;
   const b=Buffer.from(all[s.name]);if(b.length<6)continue;
   const cfg=all[s.name.replace(/-ResolvedFeatures$/i,'')];
   activeSeed=seeds.get(sha.slice(0,8)+'|'+s.name.replace(/-ResolvedFeatures$/i,''));
   if(!activeSeed)continue;
   const original=walk(b,cfg,c,targets,7,sha.slice(0,8),s.id),v=walk(b,cfg,c,targets,8,sha.slice(0,8),s.id);
   for(const count of [stat,m]){
    add(count,'streams');add(count,'baselineIndexed',original.agree);
    add(count,'checkedWidthsIndexed',v.agree);
    add(count,'baselineFull',Number(original.full));add(count,'checkedWidthsFull',Number(v.full));
    add(count,'laterThanBaseline',Number(v.agree>original.agree));
    add(count,'fewerThanBaseline',Number(v.agree<original.agree));
    add(count,'verifiedNamedNodeDisagreements',v.disagree);
   }
   add(stop,'base.'+original.stop);add(stop,'checked.'+v.stop);
   rows.push([sha.slice(0,8),s.id,c,original,v]);
  }
 }
}
console.log(JSON.stringify({stat,by,stop,probes,details:details.sort(),rows:rows.sort(),ink:ink.sort(),historyItems:historyItems.sort(),cabinetTails:cabinetTails.sort()},null,2));
