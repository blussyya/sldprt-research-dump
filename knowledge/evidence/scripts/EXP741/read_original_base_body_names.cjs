'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const path=require.resolve('../EXP729/ice_side_name_replay.cjs');
let source=fs.readFileSync(path,'utf8');
const start=source.indexOf('const reader=');
const end=source.indexOf('\nconst scope=',start);
if(start<0||end<0)throw Error('ICE chooser reader boundaries');
const checked=String.raw`
READ['@observedIceScope']=(r,o)=>{
 const start=r.p;
 o.comp=r.objectAs('@comp','ICE scope component');
 if(o.comp?.class!=='@comp'||o.comp.kind!==101||o.comp.kind2!==101)
  throw Error('ICE scope component shape at '+start);
 const p=r.p;
 const tags=[];
 for(let j=0;j<48;j+=2){
  const at=p+j,t=r.b.readUInt16LE(at);
  let n=t>=0x8000?r.classes.get(t&0x7fff)?.name??r.pre[t&0x7fff]:r.objects.get(t)?.class;
  if(t===65535&&r.b.readUInt16LE(at+2)===1&&r.b.readUInt16LE(at+4)<64)
   n=r.b.subarray(at+6,at+6+r.b.readUInt16LE(at+4)).toString('ascii');
  if(n)tags.push([j,n,t]);
 }
 r.edgeEnds.push(['iceScopePrefix',r.currDigest.slice(0,8),r.saveCode,o.at,start,p,
      r.iceBodyProof?.node?.id??null,tags,r.b.subarray(p,p+44).toString('hex'),
      r.iceBodyProof?.h1??null,r.next,r.start]);
 r.scopeFaceMode=true;
 try{o.face=r.object('ICE scoped face');}finally{r.scopeFaceMode=false;}
 if(o.face?.class!=='@shortChooserFace')throw Error('unchecked ICE scoped face class at '+p);
 r.edgeEnds.push(['iceScopeBodyEnd',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,o.face.at,
                 r.b.subarray(r.p,r.p+52).toString('hex')]);
};

const selectorChooser=READ.moPerBodyChooserData_c;
READ.moPerBodyChooserData_c=(r,o)=>{
 if(!r.iceBodyProof)return selectorChooser(r,o);
 r.iceSelectingBody=true;
 try{selectorChooser(r,o);}finally{r.iceSelectingBody=false;}
};
const scopeFirstName=READ['@shortChooserFirst'];
READ['@shortChooserFirst']=(r,o)=>{
 if(!r.iceSelectingBody&&!r.postIceVertexName)return scopeFirstName(r,o);
 const a=r.p;
 r.expect(0,r.u16(),'ICE chooser name context');
 o.frame=r.objectAs('@shortChooserLink','chooser feature link');
 if(o.frame?.class!=='@shortChooserLink')throw Error('ICE chooser feature link at '+a);
 o.ordinal=r.u32();
 o.trailer=r.u32();
 if(o.trailer!==0&&o.trailer!==0xffffffff)throw Error('ICE chooser name trailer at '+r.p);
 r.edgeEnds.push(['iceChooserLongName',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,
     o.frame.id,o.frame.second,o.ordinal,o.trailer]);
};

const oldPlaneData=READ.moFaceRefPlnData_c;
READ.moFaceRefPlnData_c=(r,o)=>{
 const before=r.next;
 oldPlaneData(r,o);
 if(!r.vertexTail||process.env.HIDDEN_PLANE_FACE!=='1'||o.ref?.class||r.next!==before||
     ![9000,11000].includes(r.saveCode))return;
 const end=r.p,site=o.at+235+Number(process.env.HIDDEN_FACE_SHIFT??0);
 if(end-o.at!==461)return;
 const t=r.b.readUInt16LE(site);
 const comp=(t&0x8000)&&t!==0xffff?(r.classes.get(t&0x7fff)?.name??r.pre[t&0x7fff]):null;
 const def=Buffer.from('ffff01000c006d6f436f6d70466163655f63','hex');
 if(t===0xffff?!r.b.subarray(site,site+def.length).equals(def):
     (!(t&0x8000)||(comp&&comp!=='moCompFace_c')||(!comp&&(t&0x7fff)>=r.start)))
  throw Error('hidden plane component tag at '+site);
 r.p=site;
 r.hiddenPlaneProbe=true;
 try{o.ref=r.objectAs('moCompFace_c','hidden plane support component');}
 finally{r.hiddenPlaneProbe=false;}
 if(o.ref?.class!=='moCompFace_c'||r.p>end+44||r.p<end-40)
  throw Error('hidden support component end at '+r.p);
 r.edgeEnds.push(['hiddenTypedPlaneSupport',r.currDigest.slice(0,8),r.saveCode,o.at,site,r.p,end,
   t,before,r.next,o.ref.index,o.ref.face?.index,o.ref.face?.names??null]);
 r.p=end;
};
const oldCompFace=READ.moCompFace_c;
READ.moCompFace_c=(r,o)=>{
 if(!r.hiddenPlaneProbe)return oldCompFace(r,o);
 o.comp=r.objectAs('@comp','hidden support component data');
 if(o.comp?.class!=='@comp'||o.comp.kind!==101||o.comp.kind2!==101)
  throw Error('hidden plane component data at '+r.p);
 r.expect(0,r.u8(),'hidden support component separator');
 r.scopeFaceMode=true;
 try{o.face=r.object('hidden support face');}finally{r.scopeFaceMode=false;}
 if(o.face?.class!=='@shortChooserFace'||o.face.names?.length!==5)
  throw Error('hidden plane support face names at '+r.p);
 if(r.object('hidden support additional face')!==null)
  throw Error('hidden support additional face is not null at '+r.p);
};
const originalScopeFace=READ['@shortChooserFace'];
READ['@shortChooserFace']=(r,o)=>{
 if(!r.scopeFaceMode&&!r.iceSelectingBody)return originalScopeFace(r,o);
 const a=r.p,h=r.bytes(38);
 if(h.readUInt32LE(0)!==1||h.readUInt32LE(4)!==0||h.readUInt32LE(8)!==6||!h.subarray(20,36).equals(S))
  throw Error('ICE scoped face prefix at '+a);
 if(r.iceSelectingBody&&r.repChains&&process.env.ICE_GROUP_REFS==='1'){

  const p=r.p;
  r.edgeEnds.push(['iceChooserGroupPrefix',r.currDigest.slice(0,8),r.saveCode,o.at,h.readUInt32LE(16),
    h.subarray(0,20).toString('hex'),p,r.next]);
  const names=[],chains=[];
  const next=r.next;
  let done=false;
  for(let j=0;j<8&&!done;j++){
   const chain=[];
   for(let k=0;k<20;k++){
    const a=r.p,q=r.object('ICE group name reference');
    if(q===null)break;
    const ref=r.objects.get(q?.ref);
    const near=[-2,-1,0,1,2].map(j=>{
      const t=(q?.ref??0)+j,v=r.objects.get(t);
      return [j,v?.class??r.classes.get(t)?.name??null,v?.at??null,v?.frame?.id??v?.id??null,v?.ordinal??null];
    });
    r.edgeEnds.push(['iceGroupRawReference',r.currDigest.slice(0,8),r.saveCode,a,q?.ref??null,near,next]);
    if(!['@shortChooserFirst','@shortChooserNext','moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c'].includes(ref?.class)||!q?.ref||q.ref>=r.next)
     throw Error('ICE group reference absent from archive at '+a);
    const row=[a,q.ref,ref.at,ref.class,ref.frame?.id??ref.fr?.id??ref.fr?.feature??ref.id??null,ref.ordinal??ref.ints?.[0]??null,ref.trailer??null];
    chain.push(row);names.push(row);
    if(k===19)throw Error('ICE group name list too long at '+a);
   }
   if(!chain.length){done=true;break;}
   chains.push(chain.length);
  }
  if(!done||!chains.length)throw Error('ICE group has no verified chain at '+p);
  r.expect(next,r.next,'ICE group reference allocation counter');
  const end=r.p,width=r.saveCode===9000?6:10;
  if(r.bytes(width).some(Boolean))throw Error('ICE group name trailing zeros at '+end);
  o.references=names;
  const group=r.iceBodyProof.nameGroupIndex??0;
  const expected=r.iceBodyProof.nameGroups?.[group];
  if(!expected||names.length!==expected[1].length||names.some((e,j)=>e[1]!==expected[1][j]))
   throw Error('ICE group references differ from earlier names at '+p);
  r.iceBodyProof.nameGroupIndex=group+1;
  r.edgeEnds.push(['iceChooserGroupRefs',r.currDigest.slice(0,8),r.saveCode,o.at,p,end,r.p,names,
      r.iceBodyProof?.id??null,h.readUInt32LE(16),r.next,chains,expected[0]]);
  return;
 }
 if(r.iceSelectingBody){
  const p=r.p,t=r.b.readUInt16LE(p),kind=r.classes.get(t&0x7fff)?.name??r.pre[t&0x7fff]??null;
  const checked=['moFromSktEnt3IntSurfIdRep_c','@shortChooserFirst','@shortChooserNext'];
  const q=checked.includes(kind)?r.object('ICE chooser face name'):
    r.objectAs('@shortChooserFirst','ICE chooser face name');
  const qend=r.p;
  if(q?.class==='@shortChooserFirst'&&q.trailer===0xffffffff)r.expect(0,r.u32(),'ICE side chooser name separator');
  const sub=[];
  for(let j=0;j<16;j++){
   const p=r.p,t=r.b.readUInt16LE(p),kind=r.classes.get(t&0x7fff)?.name??r.pre[t&0x7fff]??null;
   if(!(t&0x8000)||!['@shortChooserFirst','@shortChooserNext','moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c'].includes(kind))break;
   const next=r.object('ICE chooser surrounding face name');
   if(next?.class==='@shortChooserFirst'&&next.trailer===0xffffffff)
    r.expect(0,r.u32(),'ICE signed surrounding name separator');
   sub.push([p,r.p,next?.class??null,next?.frame?.id??next?.fr?.id??next?.fr?.feature??null,
      next?.frame?.second??next?.fr?.second??next?.fr?.stamp??null,next?.ordinal??null,next?.ints??null,next?.trailer??null]);
  }
  r.edgeEnds.push(['iceActualChooserName',r.currDigest.slice(0,8),r.saveCode,o.at,p,qend,r.p,
                    q?.class??null,q?.frame?.id??q?.fr?.id??q?.fr?.feature??null,
                    q?.frame?.second??q?.fr?.second??q?.fr?.stamp??null,
                    q?.ordinal??null,q?.trailer??null,q?.ints??null,q?.child?.class??null,
                    r.b.subarray(r.p,r.p+52).toString('hex'),r.iceBodyProof?.node?.id??null,sub]);
  if(q?.class==='moFromSktEnt3IntSurfIdRep_c'){
   if(process.env.ICE_DERIVED_CHOOSER!=='1')
    throw Error('unchecked derived ICE chooser continuation at '+r.p);
   if(!q.ints||q.ints[1]!==-1||q.ints[2]!==0||!sub.length)
    throw Error('unsupported derived ICE chooser frame at '+p);
  }
  const ordinaryWidth=r.saveCode===9000?10:14;
  const derivedTail=process.env.ICE_DERIVED_TAIL==='1'&&q?.class==='moFromSktEnt3IntSurfIdRep_c'&&
      r.iceBodyProof?.nameGroups?.length===1;
  const width=derivedTail?ordinaryWidth-2+Number(process.env.ICE_DERIVED_TAIL_SHIFT??0):ordinaryWidth;
  const tail=r.p;
  if(r.bytes(width).some(Boolean))throw Error('unchecked ICE chooser face zero trailer at '+r.p);
  if(derivedTail){
   const tag=r.b.readUInt16LE(r.p+4);
   const cls=tag&0x8000?r.classes.get(tag&0x7fff)?.name??r.pre[tag&0x7fff]:null;
   if(cls!=='moBBoxCenterData_c')throw Error('unchecked derived ICE chooser bounding box at '+r.p);
   r.edgeEnds.push(['iceDerivedLastFaceEnd',r.currDigest.slice(0,8),r.saveCode,o.at,tail,width,r.p+4,tag]);
  }
  const refClasses=new Set(['@shortChooserFirst','@shortChooserNext','moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c']);
  const flatten=(name,seen=new Set())=>{
   const row=name?.ref?r.objects.get(name.ref):name;
   if(!row?.index||!refClasses.has(row.class)||seen.has(row.index))
    throw Error('unverified chooser naming child at '+p);
   seen.add(row.index);
   return row.child?[row.index,...flatten(row.child,seen)]:[row.index];
  };
  const refs=[q,...sub.map(v=>[...r.objects.values()].find(t=>t.at===v[0]))].flatMap(v=>flatten(v));
  r.edgeEnds.push(['iceChooserFaceIndices',r.currDigest.slice(0,8),r.saveCode,o.at,
    h.readUInt32LE(16),h.subarray(0,20).toString('hex'),refs,r.p,this?.next??r.next]);
  o.faceNames=[q,sub];
  if(r.iceBodyProof&&r.iceSelectingBody){
   r.iceBodyProof.nameGroups??=[];
   r.iceBodyProof.nameGroups.push([o.at,refs]);
  }
  r.edgeEnds.push(['iceChooserFaceEnd',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,width,
                   r.b.readUInt16LE(r.p),h.readUInt32LE(16)]);
  return;
 }
 o.names=[];
 for(let j=0;j<10;j++){
  const p=r.p,tag=r.b.readUInt16LE(p),k=r.classes.get(tag&0x7fff)?.name??r.pre[tag&0x7fff]??null;
  let q;
  if(r.iceSelectingBody&&j<2){
   q=r.objectAs(j===0?'@shortChooserFirst':'@shortChooserNext','ICE chooser seeded name role');
  }else{
   if(!(tag&0x8000)||!['@shortChooserFirst','@shortChooserNext'].includes(k))break;
   q=r.object('ICE scope face name');
  }
  if(r.iceSelectingBody)r.edgeEnds.push(['iceChooserNameRow',r.currDigest.slice(0,8),r.saveCode,o.at,p,r.p,j,
   q?.class??null,q?.ref??null,q?.frame?.id??null,q?.frame?.second??null,q?.ordinal??null,q?.trailer??null]);
  if(!Number.isInteger(q?.frame?.id))throw Error('ICE face name link at '+p);
  o.names.push([p,r.p,q.class,q.frame.id,q.frame.second,q.ordinal,r.b.readUInt16LE(p+6),q.trailer??null]);
 }
 if(!o.names.length)throw Error('ICE scope face without names at '+a);
 const end=r.p;
 r.edgeEnds.push([r.scopeFaceMode?'iceScopeFaceNames':'iceChosenFaceNames',r.currDigest.slice(0,8),r.saveCode,o.at,a,end,o.names,
                 r.b.subarray(end,end+52).toString('hex'),r.next,h.readUInt32LE(16)]);
 if(r.iceSelectingBody&&process.env.ICE_NEXT_TEST==='1')throw Error('observed all typed ICE chooser names at '+r.p);
 const n=r.saveCode===9000?10:14;
 if(r.bytes(n).some(Boolean))throw Error('ICE scope face end differs at '+r.p);
};


const oldFromObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 if(where==='ext ref'&&this.icePassed&&process.env.NEXT_VERTEX_NAMES==='1'){
  const tag=this.b.readUInt16LE(this.p);
  const name=tag&0x8000?this.classes.get(tag&0x7fff)?.name??this.pre[tag&0x7fff]:null;
  if(name==='moSketchExtRef_w'){
   const original=READ[name];
   READ[name]=(r,o)=>postVertexReceiver(r,o,original);
   try{return oldFromObject.call(this,where);}finally{READ[name]=original;}
  }
 }
 if(where!=='from end spec'||!this.iceBodyProof||this.saveCode!==9000||
    process.env.ICE_FROM_WIDTH!=='1')
  return oldFromObject.call(this,where);
 const o=this.iceBodyProof,old=this.p,site=old-4+Number(process.env.ICE_FROM_SHIFT??0);
 const tag=this.b.readUInt16LE(site),short=tag&0x7fff;
 const type=tag>=0x8000&&tag!==0xffff?(this.classes.get(short)?.name??this.pre[short]):null;
 if(type!=='moFromEndSpec_c'||this.b.readUInt16LE(old)!==0||o.x8?.length!==16)
  throw Error('unverified preceding ICE from-end form at '+site);
 const first=this.next;
 o.x8=o.x8.slice(0,8);
 this.p=site;
 const v=oldFromObject.call(this,where);
 if(v?.class!=='moFromEndSpec_c'||this.p!==site+34||this.next!==first+1)
  throw Error('incorrect ICE from-end object at '+site);
 this.edgeEnds.push(['iceTrueFromEnd',this.currDigest.slice(0,8),this.saveCode,o.at,old,site,this.p,
  first,v.index,this.b.subarray(site+2,this.p).every(x=>x===0)]);
 return v;
};


const priorPostVertex=READ.moVertexRef_c;
READ.moVertexRef_c=(r,o)=>{
 if(!r.icePassed||process.env.NEXT_VERTEX_NAMES!=='1')return priorPostVertex(r,o);
 const begin=r.p,head=r.bytes(38);
 if(head.readInt32LE(0)!==-1||head.readInt32LE(4)!==-1||head.readUInt32LE(8)!==3||
    !head.subarray(20,36).equals(S)||head.readUInt16LE(36)!==0)
  throw Error('unverified post-ICE vertex prefix at '+begin);
 const start=r.p,rows=[];
 const supported=['@shortChooserFirst','@shortChooserNext','moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c'];
 for(let i=0;i<12;i++){
  const p=r.p,tag=r.b.readUInt16LE(p),kind=r.classes.get(tag&0x7fff)?.name??r.pre[tag&0x7fff];
  if(!(tag&0x8000)||!supported.includes(kind))break;
  let q;
  r.postIceVertexName=true;
  try{q=r.object('post-ICE vertex naming row');}finally{r.postIceVertexName=false;}
  if(!q?.class)throw Error('post-ICE typed name at '+p);
  if(q?.class==='@shortChooserFirst'&&q.trailer===0xffffffff)r.expect(0,r.u32(),'signed vertex name zeros');
  rows.push([p,r.p,q.class,q.frame?.id??q.fr?.id??q.fr?.feature??null,q.frame?.second??q.fr?.second??q.fr?.stamp??null,
    q.ordinal??q.ints?.[0]??q.endIndex??null,q.trailer??null,q.index,q.child?.index??q.child?.ref??null]);
 }
 const end=r.p;
 r.edgeEnds.push(['postIceVertexRows',r.currDigest.slice(0,8),r.saveCode,r.icePassed,o.at,start,end,rows,
   r.b.subarray(end,end+64).toString('hex')]);
 const width=r.saveCode===9000?16:20,site=end+width;
 if(rows.length<3||rows.length>8||rows.some(q=>q[3]===null)||r.bytes(width).some(Boolean))
  throw Error('post-ICE vertex row count or reserved bytes at '+end);
 const derived=rows.some(q=>q[2]==='moFromSktEnt3IntSurfIdRep_c');
 const d=derived?2:0,e=r.b.subarray(site,site+52-d);
 if((!derived&&e.readUInt16LE(0)!==0)||e.readInt32LE(18-d)!==-12345||e.readInt32LE(22-d)!==-12345||e.readUInt32LE(30-d)!==9000)
  throw Error('post-ICE vertex receiver at '+site);
 o.postReceiverWidth=52-d;
 r.vertexNotes.push([r.currDigest.slice(0,8),r.saveCode,o.at,begin,start,r.p,
                     rows.map(q=>q[5]).join(','),rows[0][3],rows[0][4]]);
};

const postVertexReceiver=(r,o,original)=>{
 const p=r.p,t=r.b.readUInt16LE(p);
 const known=(t&0x8000)&&r.classes.get(t&0x7fff)?.name==='moCompVertex_c';
 if(!r.icePassed||process.env.NEXT_VERTEX_NAMES!=='1'||!known)return original(r,o);
 o.ent=r.object('ext entity');
 const width=o.ent?.vertex?.postReceiverWidth;
 if(![50,52].includes(width))throw Error('post-ICE receiver object at '+p);
 const at=r.p,b=r.bytes(width);
 r.expect('Vertex',r.str(),'post-ICE receiver word');
 r.vertexNotes.at(-1).push(at,r.p,b.readUInt32LE(width-50?2:0),0,o.ent.index);
 r.edgeEnds.push(['postIceCountedVertexBoundary',r.currDigest.slice(0,8),r.saveCode,r.icePassed,p,o.ent.vertex.at,
    at,r.p,width]);
};
for(const name of ['@shortChooserFirst','moVertexRef_c']){
 const prev=READ[name];
 READ[name]=(r,o)=>{
  const start=r.p;
  try{return prev(r,o);}
  catch(e){
   if(r.icePassed&&r.currDigest)
    r.edgeEnds.push(['postIceNameStop',r.currDigest.slice(0,8),r.saveCode,r.icePassed,name,o.at,start,r.p,
      e.message.split(' at ')[0],r.probePath?.slice(-8),r.facePlane?.at??null,
      r.b.subarray(start,Math.min(start+180,r.p+36)).toString('hex')]);
   throw e;
  }
 };
}

const configurationFolder=READ.moConfigTableFolder_c;
READ.moConfigTableFolder_c=(r,o)=>{
 if(configurationFolder)return configurationFolder(r,o);
 const a=r.p;
 o.node=r.object('configuration table node');
 if(o.node?.class!=='@node'||!Number.isInteger(o.node.id))
   throw Error('unverified configuration table node at '+a);
 if(o.node.children.some(q=>q?.class!=='moDesignTableFeature_c'))
   throw Error('unverified configuration table child at '+r.p);
 const end=r.p;
 if(r.saveCode===17000&&o.node.children.length===1&&process.env.DESIGN_FOLDER_END==='1'){
   const tag=Buffer.from('ffff010012006d6f50726f66696c65466561747572655f63','hex');
   const width=4+Number(process.env.DESIGN_FOLDER_END_SHIFT??0);
   if(r.b.subarray(end,end+width).some(Boolean)||
      !r.b.subarray(end+width,end+width+tag.length).equals(tag))
     throw Error('configuration folder trailing field at '+end);
   r.bytes(width);
 }
 r.edgeEnds.push(['checkedConfigurationTableFolder',r.currDigest.slice(0,8),r.saveCode,o.at,a,o.node.id,
    o.node.children.map(q=>[q.at,q.end,q.node?.id]),r.p,r.next]);
};
const designTable=READ.moDesignTableFeature_c;
READ.moDesignTableFeature_c=(r,o)=>{
 if(designTable)return designTable(r,o);
 const a=r.p;
 o.node=r.object('design table node');
 if(o.node?.class!=='@node'||!Number.isInteger(o.node.id)||o.node.children.length)
   throw Error('unverified design table node at '+a);
 r.edgeEnds.push(['checkedDesignTableNodeOnly',r.currDigest.slice(0,8),r.saveCode,o.at,a,o.node.id,r.p,
    r.next,o.node.created?.version,o.node.modified?.version]);
};

const featureFolder=READ.moFtrFolder_c;
READ.moFtrFolder_c=(r,o)=>{
 if(featureFolder)return featureFolder(r,o);
 o.node=r.object('feature folder node');
 if(o.node?.class!=='@node')throw Error('unchecked feature folder node at '+r.p);
 const start=r.p;
 r.expect(0,r.u32(),'feature folder first field');
 const ptr=r.p;
 const link=r.object('feature folder marker link');
 const end=r.p;
 const self=[...Array(44)].map((_,i)=>[i,r.b.readUInt16LE(end+i)]).filter(t=>t[1]===o.index);
 const closing=o.node.name?.endsWith('___EndTag___');
 if(closing){
  const opener=r.objects.get(link?.ref);
  if(!['moNotesAreaFtrFolder_c','moFtrFolder_c'].includes(opener?.class)||opener.at>=o.at)
    throw Error('nonlocal feature folder opener at '+ptr);
  const wanted=[0,0,1,1,0,1];
  const got=wanted.map(()=>r.u32());
  if(got.some((q,j)=>q!==wanted[j]))throw Error('unexpected feature folder footer at '+end);
  r.edgeEnds.push(['closedFeatureFolderMarker',r.currDigest.slice(0,8),r.saveCode,o.at,o.index,o.node.id,
     start,ptr,opener.at,link.ref,opener.class,end,r.p,r.next]);
 }else{
  if(link?.class!=='moFtrFolder_c'||link.at<=o.at||!link.node?.name?.endsWith('___EndTag___'))
    throw Error('unsupported opening feature folder marker at '+ptr);
  r.edgeEnds.push(['openedFeatureFolderMarker',r.currDigest.slice(0,8),r.saveCode,o.at,o.index,o.node.id,
    start,ptr,link.at,link.index,r.p,r.next]);
 }
};
const shapeFolder=READ.moFeatSurfaceBodyFolder_c;
READ.moFeatSurfaceBodyFolder_c=(r,o)=>{
 if(shapeFolder)return shapeFolder(r,o);
 const a=r.p;
 o.node=r.object('surface-body feature folder node');
 if(o.node?.class!=='@node')throw Error('unchecked imported feature surface folder at '+a);
 r.edgeEnds.push(['importSurfaceFolderNode',r.currDigest.slice(0,8),r.saveCode,o.at,a,o.node.id,r.p,r.next,
     r.b.subarray(r.p,r.p+92).toString('hex')]);
 throw Error('checked imported surface folder node only at '+r.p);
};

const earlierBaseBody=READ.moBaseBody_c;
READ.moBaseBody_c=(r,o)=>{
 if(earlierBaseBody)return earlierBaseBody(r,o);
 o.node=r.object('base-body feature node');
 if(o.node?.class!=='@node'||o.node.children.length)throw Error('unchecked base-body feature node at '+r.p);
 const start=r.p;
 const h=[r.u32(),r.u16(),r.u32()];
 if(h.join(',')!=='0,0,1')throw Error('unchecked base body header at '+start);
 const tag=[r.u16(),r.u16()];
 r.expect(1,tag[0],'base body code leading word');
 r.expect(0,r.u32(),'base body additional codes');
 r.expect(0,r.u16(),'base body code trailing word');
 const bodyFields=[r.u32(),r.u32(),r.u32()];
 if(bodyFields[0]!==1||![101,103].includes(bodyFields[1])||bodyFields[2]!==0)
  throw Error('unchecked base body kind at '+r.p);
 r.expect(0,r.u32(),'base body scope count');
 const z=[r.u32(),r.u16(),r.u16()];
 if(z.join(',')!=='0,0,1')throw Error('unchecked base body scope tail at '+r.p);
 if(r.bytes(18).some(Boolean))throw Error('base body spec prefix zeros at '+r.p);
 r.expect(1,r.u32(),'base body spec flag');
 const specAt=r.p;
 o.spec=r.objectAs('moPMarkRecord_c','base-body feature spec');
 if(o.spec?.class!=='moPMarkRecord_c')throw Error('base body spec type at '+specAt);
 const tail=r.p;
 r.expect('',r.str(),'base body first import alias');
 r.expect(1,r.u32(),'base body import-name count');
 const nameAt=r.p;
 const name=r.str();
 if(!name||name.length>300)throw Error('unverified import alias at '+nameAt);
 const after=r.p;
 const textField=(at)=>{
  const v=r.b.readUInt16LE(at);
  if(v===65535&&r.b.readUInt16LE(at+2)===1){
    const n=r.b.readUInt16LE(at+4);
    if(n<70)return r.b.subarray(at+6,at+6+n).toString('ascii');
  }
  if(!(v&0x8000))return null;
  return r.classes.get(v&0x7fff)?.name??r.pre[v&0x7fff]??null;
 };
 let next=null,skip=null;
 const rest=r.b.length-after;
 if(rest<=8&&!r.b.subarray(after).some(Boolean)) {
   skip=rest;
 }else if(textField(after)) {
   next=textField(after);skip=0;
 }else if(r.b.readUInt32LE(after)===0&&textField(after+4)){
   next=textField(after+4);skip=4;
 }
 r.edgeEnds.push(['baseBodyNamedImport',r.currDigest.slice(0,8),r.saveCode,o.at,o.node.id,start,specAt,tail,
   nameAt,after,name.length,name===o.node.name,skip,next,rest]);
 if(skip===null)throw Error('unverified next base body record at '+after);
 r.bytes(skip);

};
const previousICE=READ.moICE_c;
READ.moICE_c=(r,o)=>{
 if(!r.lastTypedProfile||r.lastTypedProfile[3]!==o.at){
  if(previousICE)return previousICE(r,o);
  throw Error('ICE outside the checked typed profile header at '+o.at);
 }
 if(process.env.ICE_BODY_TEST==='1'){
  r.iceBodyProof=o;
  try{previousICE(r,o);}
  catch(e){
   r.edgeEnds.push(['iceBodyStop',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,e.message.split(' at ')[0],
     Object.keys(o),o.node?.id??null,o.scope?.length??null,r.next]);
   throw e;
  }finally{r.iceBodyProof=null;}
  r.icePassed=r.p;
  r.edgeEnds.push(['iceBodyClosed',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,o.node?.id??null,
    o.scope?.length??null,o.spec?.class??null,o.from?.class??null,r.next]);
  return;
 }
 const start=r.p;
 const frame=r.object('ICE feature node');
 if(frame?.class!=='@node'||!frame.id||frame.id===0xffffffff)
   throw Error('ICE does not have the checked feature node at '+start);
 o.node=frame;
 const p=r.p;
 const tags=[];
 for(let j=0;j<62;j+=2){
   const w=r.b.readUInt16LE(p+j);
   const k=w<0x8000?r.objects.get(w)?.class:r.classes.get(w&0x7fff)?.name??r.pre[w&0x7fff];
   if(k)tags.push([j,k,w]);
 }
 r.edgeEnds.push(['iceNodeRead',r.currDigest.slice(0,8),r.saveCode,o.at,start,frame.at,p,
  frame.id,frame.created?.version??null,frame.children?.map(x=>[x?.class??null,x?.ref??null])??null,
  r.lastTypedProfile,tags,r.next]);
 throw Error('diagnostic checked ICE node ends at '+p);
};
`;
source=source.slice(0,start)+'const reader='+JSON.stringify(checked)+';'+source.slice(end);
vm.compileFunction(source,['require'])(createRequire(path));
