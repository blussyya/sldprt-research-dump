'use strict';
// Check indexed sketch angular dimensions in a continuous archive walk.
// EXP-642. Walk indexed feature nodes with the checked release widths.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const mode=8;
const [root,maps,index,reader,angles]=process.argv.slice(2).map(x=>p.resolve(x));
const {Reader,READ,feature}=require('../EXP079/archive.js');
require('../EXP079/classes.js');
const {readConfig0}=require('../EXP079/config0.js');
const {streams}=require(p.join(reader,'src/parasolid/partition.js'));
const wanted=new Map(),stat={},stop={},by={},rows=[];
const add=(obj,k,n=1)=>{obj[k]=(obj[k]??0)+n;};
for(const [d,i,rows] of JSON.parse(fs.readFileSync(index,'utf8'))){
 if(!wanted.has(d))wanted.set(d,new Map());
 wanted.get(d).set(i,new Map(rows));
}
const angleByStream=new Map(),angleChecks=[];
for(const row of JSON.parse(fs.readFileSync(angles,'utf8'))){
 const [part,stream,,,at]=row;
 const key=part+':'+stream;
 if(!angleByStream.has(key))angleByStream.set(key,new Map());
 angleByStream.get(key).set(at,row);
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
 READ['@node']=namedCommon;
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
 feature(r,o);
 const a=r.p,b=r.b;
 const checked=a+18<=b.length&&word(b,a)===0&&b.readDoubleLE(a+2)===1&&b.readDoubleLE(a+10)===1;
 o.a=r.u16();o.scale=[r.f64(),r.f64()];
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
function angle(r,o){
 const row=r.angleByAt?.get(o.at);
 if(!row)throw Error('angular dimension is outside the checked counted list');
 const [part,stream,code,sketch,at,body,value,meta,foot,end,kind,mode,flag,handles]=row;
 const widths=[end-foot,meta-value];
 const oldParam=READ.moAngleParameter_c;
 const parseParameter=(s,x)=>{
  x.node=s.object('parameter node');
  if(s.p!==value)throw Error('angular parameter ends before or after its checked value');
  x.value=s.f64();
 };
 if(r.p!==body||r.u32()!==0)throw Error('angular dimension header mismatch');
 READ.moAngleParameter_c=parseParameter;
 try{o.param=r.object('angular parameter');}finally{READ.moAngleParameter_c=oldParam;}
 if(o.param?.class!=='moAngleParameter_c'||r.p!==value+8)throw Error('angular parameter mismatch');
 const [start]=handles[0];
 o.preHandle=r.bytes(start-r.p);
 o.handles=[];
 for(const [start,finish,kind,slot] of handles){
  if(r.p!==start)throw Error('angular handle start differs');
  const h=r.object('angular handle');
  if(r.p!==finish||kind&&h?.class!==kind||slot!==null&&h?.id!==slot||slot===null&&h!==null)
   throw Error('angular handle differs');
  o.handles.push(h);
 }
 if(r.p!==foot)throw Error('angular footer start differs');
 o.footer=r.bytes(widths[0]);
 angleChecks.push([part,stream,code,sketch,at,body,end,flag,mode,o.handles.map(h=>h?.class??null)]);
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
 for(const re of [/no reader for [A-Za-z_][A-Za-z_0-9]*/,/unknown class index/,/angular [a-z ]+/,/truncated/,/component marker mismatch/,/component sentinel mismatch/,
                  /unvalidated 39-byte component archive reader/,/configuration0 incomplete/,/top level reference/,/bad class name/,/string length/,/no .* after/]){
  const v=s.match(re);if(v)return v[0].replace(/ after.*/,'');
 }
 return e instanceof RangeError?'range error':'reader assertion';
}
function walk(b,c0,c,targets,changed,part,stream){
 const legacy=b.readUInt16LE(2)===65535;
 let r,e,tops=[];
 READ['@comp']=known;
 try{
  const previous=legacy&&c0?readConfig0(Buffer.from(c0)):null;
  if(legacy&&!previous?.end)throw Error('configuration0 incomplete');
  r=new Reader(b,legacy?previous.next:b.readUInt32LE(0),pre(b));
  r.saveCode=c;r.legacy=legacy;r.p=legacy?0:4;r.targets=targets;r.mode=changed;r.inkChecks=[];r.historyChecks=[];r.cabinetChecks=[];r.angleByAt=angleByStream.get(part+':'+stream);
  if(changed)READ['@comp']=patch;
  if(changed>=2&&c>=6000&&c<=12000)applyFolders();
  if(changed>=3&&c>=5000&&c<=11000)READ.moDetailCabinet_c=earlierCabinet;
  if(changed>=5)READ.moInkMarkupFolder_c=newInk;
  if(changed>=6)READ.moHistoryFeatItemData_c=checkedHistory;
  if(changed>=8)READ.sgAnglDim=angle;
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
 }catch(err){e=err;}finally{READ['@comp']=known;delete READ.sgAnglDim;restore();}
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
 if(changed>=7&&r)for(const [o,k,mark,next,shifted] of r.cabinetChecks){
   const j=tops.indexOf(o),s=tops[j+1], ref=r.objects.get(mark);
   cabinetTails.push([part,stream,c,k,mark,next,shifted,s?.class??null,s?.node?.id??null,
                      r.targets.get(next),Boolean(e),ref?.class??null,r.start]);
 }
 return {agree,disagree,topCount:tops.length,lastClass:tops.at(-1)?.class??null,firstStopped:r?.p??null,cursor:tops.filter(x=>x?.end).at(-1)?.end??0,full:!e&&Boolean(r)&&(b.length-r.p===0||b.length-r.p===2&&b.readUInt16LE(r.p)===0),stop:reason(e)};
}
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
   const original=walk(b,cfg,c,targets,mode-1,sha.slice(0,8),s.id),v=walk(b,cfg,c,targets,mode,sha.slice(0,8),s.id);
   for(const count of [stat,m]){
    add(count,'streams');add(count,'baselineIndexed',original.agree);
    add(count,'checkedWidthsIndexed',v.agree);
    add(count,'baselineFull',Number(original.full));add(count,'checkedWidthsFull',Number(v.full));
    add(count,'laterThanBaseline',Number(v.agree>original.agree));
    add(count,'fewerThanBaseline',Number(v.agree<original.agree));
    add(count,'verifiedNamedNodeDisagreements',v.disagree);
   }
   add(stop,'base.'+original.stop);add(stop,'checked.'+v.stop);
   if(original.agree!==v.agree||original.full!==v.full)rows.push([sha.slice(0,8),s.id,c,original,v]);
  }
 }
}
console.log(JSON.stringify({stat,by,stop,probes,details:details.sort(),rows:rows.sort(),ink:ink.sort(),historyItems:historyItems.sort(),cabinetTails:cabinetTails.sort(),angleChecks:angleChecks.sort()},null,2));
