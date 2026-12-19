'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const specific=p.resolve(__dirname,'../EXP079');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(specific,'archive.js'));
require(p.join(specific,'config0.js'));
const out=[];
const faceClasses=process.argv.includes('--face-classes');
const classesOnly=process.argv.includes('--classes-only');
const baseClasses=new Set(['moFR_c','moExtObject_c','moCStringHandle_c','moUnitComponent_c','moNodeName_c']);
const nameClasses=new Set(['moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c']);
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
 if(r.str()!==''||r.u32()!==0)throw Error('configuration atom spacer');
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
const numberUnit=READ.moNumberUserUnits_c;
READ.moPercentUserUnits_c=(r,o)=>{
 numberUnit(r,o);
 if(r.u32()!==2||!r.b.subarray(r.p,r.p+23).equals(decl('moUnitComponent_c')))
  throw Error('unchecked percent unit trailer at '+r.p);
};
const densityUnit=READ.moDensityUnits_c;
READ.moDensityUnits_c=(r,o)=>{
 const a=r.p;
 if(r.saveCode>=18000||r.b[a+66]!==1)return densityUnit(r,o);
 numberUnit(r,o);
 o.mass=r.u16();o.length=r.u16();
 if(r.u8()!==1)throw Error('embedded density units flag');
 const base=READ.moLengthUserUnits_c;
 READ.moLengthUserUnits_c=(x,y)=>{numberUnit(x,y);y.flags=x.u16();};
 try{o.massUnit=r.object('checked density mass unit');o.lenUnit=r.object('checked density length unit');}
 finally{READ.moLengthUserUnits_c=base;}
 if(o.massUnit?.class!=='moLengthUserUnits_c'||o.lenUnit?.class!=='moLengthUserUnits_c')
  throw Error('bad embedded density units');
 o.tail=r.bytes(8);
 if(!r.b.subarray(r.p,r.p+30).equals(decl('moFloatNumberUserUnits_c')))
  throw Error('density ending disagrees with float unit tag at '+r.p);
};
const oldObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 if(where==='part slot1'&&this.curr==='d0d61cde'){
  const start=this.p,b=this.b,end=start+720;
  if(!b.subarray(end,end+18).equals(decl('moCompFace_c')))throw Error('unchecked configuration face prefix');
  for(let j=start;j+2<=end;j++){
   const t=b.readUInt16LE(j),m=t===0xffff?b.readUInt16LE(j+4):0;
   const literal=m>=4&&m<=64&&j+6+m<=end&&b.readUInt16LE(j+2)<=9&&
    /^[A-Za-z_][A-Za-z_0-9]+$/.test(b.subarray(j+6,j+6+m).toString('ascii'));
   if(t===0x7fff||literal||t>=0x8000&&this.classes.has(t&0x7fff))
    throw Error('possible allocation in configuration face prefix');
  }
  this.checkedConfigFace=true;
  this.facePrelude=[start,end,this.next];
  this.p=end;
 }
 return oldObject.call(this,where);
};
const oldCompFace=READ.moCompFace_c;
READ.moCompFace_c=(r,o)=>{
 if(!r.checkedConfigFace)return oldCompFace(r,o);
 r.configBodyComponent=true;
 try{o.comp=r.object('checked configuration face component');}
 finally{r.configBodyComponent=false;}
 if(o.comp?.class!=='moUnitComponent_c'||r.u8()||
    !r.b.subarray(r.p,r.p+17).equals(decl('moFaceRef_c')))
  throw Error('unverified configuration face child');
 r.checkedConfigFaceChild=r.p;
 o.face=r.object('checked configuration face reference');
};
const oldFaceRef=READ.moFaceRef_c;
READ.moFaceRef_c=(r,o)=>{
 if(o.at!==r.checkedConfigFaceChild)return oldFaceRef(r,o);
 r.facePrelude.push(o.at,o.index,r.next);
 return oldFaceRef(r,o);
};
const originalComp=READ['@comp'];
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
READ['@comp']=(r,o)=>{
 const at=r.p;
 if(![15000,16000,18000].includes(r.saveCode)||r.b.readUInt16LE(at)!==2||!r.b.subarray(at+43,at+59).equals(Buffer.alloc(16,255)))
  throw Error('unchecked component width at '+at);
 const legacy=r.legacy;r.legacy=true;try{originalComp(r,o);}finally{r.legacy=legacy;}
 r.bytes(r.saveCode>=18000?40:36);
};
const standaloneUnit=READ.moUnitComponent_c;
READ.moUnitComponent_c=(r,o)=>{
 if(r.configBodyComponent)return READ['@comp'](r,o);
 return standaloneUnit(r,o);
};
READ.moCompSolidBody_c=(r,o)=>{
 r.configBodyComponent=true;
 try{o.comp=r.object('configuration body component');}finally{r.configBodyComponent=false;}
 if(o.comp?.class!=='moUnitComponent_c')throw Error('unverified configuration component class');
 const chains=r.repChains;r.repChains=true;
 try{o.face=r.object('configuration body named face');}finally{r.repChains=chains;}

};
READ.uoModelData_c=(r,o)=>{
 const start=r.p;
 const body=r.b.indexOf(decl('moCompSolidBody_c'),start);
 const atom0=r.b.indexOf(decl('moAtom_c'),start);
 if(body<start||atom0<body||atom0-body>1200){
   if(body<start||r.curr!=='4803f393'||body-start!==685)throw Error('unverified model body marker');
 }
 const candidate=[];
 for(let a=start;a<body-1;a++){
  const t=r.b.readUInt16LE(a);
  if((t>=0x8000&&r.classes.has(t&0x7fff))||t===0x7fff)
   candidate.push([a,t]);
 }
 r.modelPreamble=[start,body,atom0,candidate];
 if(candidate.length)throw Error('possible allocated object in configuration model preamble');
 r.p=body;
 o.body=r.object('typed configuration body in model data');
 r.modelBodyEnd=[r.p,r.next,o.body.index,o.body.face?.index??null];
 if(r.p!==atom0)throw Error('configuration atom is not at body end, +'+(atom0-r.p));
};
for(const dir of ['test files original','test files new','test files online']){
 const folder=p.join(root,dir);
 for(const f of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,f)),id=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!['c613782b','4803f393','d0d61cde'].includes(id))continue;
  const all=P.streams(raw);
  for(const [k,b] of Object.entries(all)){
   if(!/(?:^|\/)Config-\d+$/.test(k))continue;
   const q=Buffer.from(b), mirror=Buffer.from(all[k+'-ResolvedFeatures']);
   const get=(m)=>{
    const x=mirror.indexOf(m);
    if(x<6||mirror.readUInt16LE(x-6)!==65535||mirror.readUInt16LE(x-2)!==m.length)return null;
    return mirror.readUInt16LE(x+m.length)&0x7fff;
   };
   const nodeClass=get('moCommentsFolder_c'), compClass=get('moCompFeature_c');
   if(nodeClass===null||nodeClass<3){out.push([id,k,'no node class',nodeClass,compClass]);continue;}
   const initial=nodeClass-2;
   const R=new Reader(q,initial,{});R.legacy=false;R.curr=id;R.saveCode=id==='c613782b'?18000:16000;
   let e=null;
   try{R.object('part');}catch(err){e=err.message;}
   if(R.modelBodyEnd&&e?.startsWith('configuration atom is not at body end')){
    try{continueAtoms(R);e='checked through counted atoms and ghosts';}catch(err){e=err.message;}
   }
   const norm=s=>typeof s==='string'?s.replace(/^.*[\\/]/,'').replace(/\.sldprt$/i,'').toLowerCase():null;
   const node=[...R.objects.values()].find(x=>x.class==='moNodeName_c'&&x.at<75);
   const docPart=norm(node?.name);

   const doc=[];
   for(const [j,o] of R.objects){
    if(o.class!=='moExtObject_c'||o.end===undefined)continue;
    const labels=(o.h??[]).map(q=>{
     const target=q.ref?R.objects.get(q.ref):q;
     return [target?.class??null,norm(target?.s),q.ref??target?.index??null];
    });
    doc.push([j,o.at,o.end,o.config,labels.map(([type,label,j])=>[type,Boolean(label&&label===docPart),j]),
     labels.length===2&&Boolean(labels[0][1]&&labels[0][1]===labels[1][1]),Boolean(docPart)]);
   }
   const cl=[...R.classes].filter(([j,v])=>baseClasses.has(v.name)||faceClasses&&nameClasses.has(v.name)).map(([j,v])=>[j,v.name]);
   if(classesOnly){
    out.push([id,k,R.next,cl]);
   }else{
    out.push([id,k,q.length,mirror.readUInt32LE(0),R.p,R.next,e,doc,cl,[initial,nodeClass,compClass],Boolean(R.atomProof)]);
   }

  }
 }
}
console.log(JSON.stringify({rows:out.sort()},null,2));
