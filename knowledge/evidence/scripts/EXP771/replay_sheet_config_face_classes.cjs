'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const specific=p.resolve(__dirname,'../EXP079');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(specific,'archive.js'));
require(p.join(specific,'config0.js'));
const out=[];
const numberUnit=READ.moNumberUserUnits_c;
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
 if(where==='part slot1'&&this.saveCode===16000){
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
 throw Error('checked configuration face class');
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
for(const dir of ['test files original','test files new','test files online']){
 const folder=p.join(root,dir);
 for(const f of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,f)),id=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(id!=='d0d61cde')continue;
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
   const R=new Reader(q,initial,{});R.legacy=false;R.saveCode=16000;
   let e=null;
   try{R.object('part');}catch(err){e=err.message;}
   if(e!=='checked configuration face class')throw Error(e);
   const cls=[...R.classes].map(([i,v])=>[i,v.name]);
   out.push([id,k,q.length,mirror.readUInt32LE(0),cls,[initial,nodeClass,compClass],R.facePrelude]);
  }
 }
}
console.log(JSON.stringify({rows:out.sort()},null,2));
