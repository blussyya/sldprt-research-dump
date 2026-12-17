'use strict';
// EXP-644. Compare the earlier note-area object and the closing folder self reference.
// EXP-642. Walk indexed feature nodes with the checked release widths.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,index,reader]=process.argv.slice(2).map(x=>p.resolve(x));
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

const original={}, folderCounts={}, forms=[], checked=[];
const simple=['moCommentsFolder_c','moSensorFolder_c','moDocsFolder_c','moEqnFolder_c'];
const folded=[...simple,'moFavoriteFolder_c','moHistoryFolder_c','moSelectionSetFolder_c','moSurfaceBodyFolder_c',
  'moSolidBodyFolder_c','moMaterialFolder_c','moRefPlane_c','moDefaultRefPlnData_c','moFtrFolder_c'];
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
function applyNextFolder(){
 READ.moFtrFolder_c=(r,o)=>{
  feature(r,o);
  if(!o.node||r.targetIndex.get(o.node.at)!==o.node.id)throw Error('folder name disagrees with index');
  const begin=r.p, b=r.b, extra=r.saveCode>=11000?4:0, off=begin+extra;
  if(off+8>b.length)throw Error('truncated feature folder');
  if(extra&&quad(b,begin)!==0)throw Error('feature folder marker not zero');
  const tag=word(b,off),cls=r.classes.get(tag&0x7fff);
  const nextNode=r.targetIndex.has(off+2);
  add(folderCounts,'indexedFolderReached');
  if(tag!==65535&&tag>=0x8000&&cls?.name&&nextNode){
   add(folderCounts,'nextShortClassWithKnownNameOffset');
   o.x=extra?r.u32():null;
   forms.push([r.part,r.streamId,r.saveCode,o.at,begin,off,'short',cls.name]);
   return;
  }
  const value=quad(b,off), item=r.objects.get(value), rec=r.classes.get(value);
  add(folderCounts,'longOrUnverifiedFolder');
  add(folderCounts,'firstWordEqualsSelfIndex',Number(value===o.index));
  add(folderCounts,'firstWordEarlierObject',Number(Boolean(item)&&item.at<o.at));
  add(folderCounts,'firstWordEarlierRegisteredClass',Number(Boolean(rec)));
  add(folderCounts,'firstWordLaterThanCurrentIndex',Number(value>o.index));
  const suffix='___EndTag___', stem=o.name?.endsWith(suffix)?o.name.slice(0,-suffix.length):null;
  add(folderCounts,'longFolderHasEndTag',Number(stem!==null));
  add(folderCounts,'firstWordMatchingOpeningName',Number(stem!==null&&item?.name===stem));
  add(folderCounts,'openedPreviously',Number(Boolean(item?.end)&&item.end<=o.at));
  add(folderCounts,'firstWordFitsShortReference',Number(value<0x7fff));
  for(const shift of [-2,2,4]){
   const k=word(b,off+shift), other=r.objects.get(k);
   add(folderCounts,'shift'+shift+'EarlierMatchingName',Number(Boolean(stem!==null&&other?.end&&other.end<=o.at&&other.name===stem)));
  }
  const next=[...r.targetIndex.keys()].find(x=>x>off)??Math.min(b.length,off+300);
  const self=[];
  for(let j=off+2;j+2<=Math.min(next,off+300);j++)if(word(b,j)===o.index)self.push(j-off);
  const candidate=stem!==null&&item?.end&&item.end<=o.at&&item.class==='moNotesAreaFtrFolder_c';
  add(folderCounts,'earlierTypedNoteArea',Number(Boolean(candidate)));
  if(candidate&&off+32<=b.length&&word(b,off+30)===o.index&&value<0x7fff){
   add(folderCounts,'earlierNoteAndSelfReference');
   for(const n of [-2,2,4]){
    const back=word(b,off+n), before=r.objects.get(back);
    const later=word(b,off+30+n);
    add(folderCounts,'previousNoteRefShift'+n,Number(back===item.index));
    add(folderCounts,'anyEarlierNoteAtShift'+n,Number(Boolean(before?.end&&before.end<=o.at&&before.class===item.class)));
    add(folderCounts,'selfRefShift'+n,Number(later===o.index));
   }
   checked.push([r.part,r.streamId,r.saveCode,o.at,off,off+30,off+32]);
  }
  forms.push([r.part,r.streamId,r.saveCode,o.at,begin,off,'long',value===o.index,item?.class??null,
              stem!==null&&item?.name===stem,value<0x7fff,self,next-off]);

  throw Error('unverified extended feature folder');
 };
}
function restore(){
 READ['@node']=oldNode;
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
function walk(b,c0,c,targets,changed,part,streamId){
 const legacy=b.readUInt16LE(2)===65535;
 let r,e,tops=[];
 READ['@comp']=known;
 try{
  const previous=legacy&&c0?readConfig0(Buffer.from(c0)):null;
  if(legacy&&!previous?.end)throw Error('configuration0 incomplete');
  r=new Reader(b,legacy?previous.next:b.readUInt32LE(0),pre(b));
  r.saveCode=c;r.targetIndex=targets;r.part=part;r.streamId=streamId;r.legacy=legacy;r.p=legacy?0:4;
  if(changed)READ['@comp']=patch;
  if(changed>=2&&c>=6000&&c<=12000)applyFolders();
  if(changed===3&&c>=5000)applyNextFolder();
  const n=r.count();
  if(n>b.length/2)throw Error('top count');
  for(let j=0;j<n;j++){
   const o=r.object('top');
   if(o&&!o.class)throw Error('top level reference');
   tops.push(o);
  }
 }catch(err){e=err;}finally{READ['@comp']=known;restore();}
 let agree=0,disagree=0;
 for(const x of tops){
  if(!x?.end||!x.node)continue;
  if(!targets.has(x.node.at))continue;
  if(targets.get(x.node.at)===x.node.id)agree++;
  else disagree++;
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
   const original=walk(b,cfg,c,targets,2),a=original,v=walk(b,cfg,c,targets,3,sha.slice(0,8),s.id);
   for(const count of [stat,m]){
    add(count,'streams');add(count,'baselineIndexed',original.agree);
    add(count,'componentWidthsIndexed',a.agree);add(count,'withFolderWidthsIndexed',v.agree);
    add(count,'baselineFull',Number(original.full));add(count,'componentWidthsFull',Number(a.full));
    add(count,'withFolderWidthsFull',Number(v.full));
    add(count,'laterThanBaseline',Number(v.agree>original.agree));
    add(count,'fewerThanBaseline',Number(v.agree<original.agree));
    add(count,'verifiedNamedNodeDisagreements',v.disagree);
   }
   add(stop,'base.'+original.stop);add(stop,'component.'+a.stop);add(stop,'folder.'+v.stop);
   if(original.agree!==v.agree||original.full!==v.full)rows.push([sha.slice(0,8),s.id,c,original,a,v]);
  }
 }
}
console.log(JSON.stringify({stat,by,stop,folderCounts,forms:forms.sort(),checked:checked.sort(),rows:rows.sort()},null,2));
