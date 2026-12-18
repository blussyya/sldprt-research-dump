'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const specific=p.resolve(__dirname,'../EXP079');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(specific,'archive.js'));
require(p.join(specific,'config0.js'));
const out=[];
const numberUnit=READ.moNumberUserUnits_c;
READ.moPercentUserUnits_c=(r,o)=>{
 numberUnit(r,o);
 if(r.u32()!==2||!r.b.subarray(r.p,r.p+23).equals(decl('moUnitComponent_c')))
  throw Error('unchecked percent unit trailer at '+r.p);
};
const originalComp=READ['@comp'];
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
READ['@comp']=(r,o)=>{
 const at=r.p;
 if(r.saveCode!==16000||r.b.readUInt16LE(at)!==2||!r.b.subarray(at+43,at+59).equals(Buffer.alloc(16,255)))
  throw Error('unchecked component width at '+at);
 const legacy=r.legacy;r.legacy=true;try{originalComp(r,o);}finally{r.legacy=legacy;}
 r.bytes(36);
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
 if(r.saveCode===16000){
  if(!r.b.subarray(r.p,r.p+17).equals(decl('moFaceRef_c')))throw Error('unverified code-16000 body face');
  r.modelComponentEnd=[o.index,o.comp.index,r.p,r.next];
 }
 const chains=r.repChains;r.repChains=true;
 try{o.face=r.object('configuration body named face');}finally{r.repChains=chains;}

};
READ.uoModelData_c=(r,o)=>{
 const start=r.p,body=start+685;
 if(!r.b.subarray(body,body+23).equals(decl('moCompSolidBody_c')))
  throw Error('unverified code-16000 model body marker');
 for(let j=start;j+2<=body;j++){
  const t=r.b.readUInt16LE(j),n=t===0xffff?r.b.readUInt16LE(j+4):0;
  const literal=n>=4&&n<=64&&j+6+n<=body&&r.b.readUInt16LE(j+2)<=9&&
    /^[A-Za-z_][A-Za-z_0-9]+$/.test(r.b.subarray(j+6,j+6+n).toString('ascii'));
  if(t===0x7fff||literal||t>=0x8000&&r.classes.has(t&0x7fff))
   throw Error('possible object in code-16000 model body prefix');
 }
 r.modelPreamble=[start,body];
 r.p=body;
 o.body=r.object('checked model-data body');
 r.modelBodyEnd=[r.p,r.next,o.body.index,o.body.face?.index??null];
 throw Error('checked code-16000 model body');
};
for(const dir of ['test files original','test files new','test files online']){
 const folder=p.join(root,dir);
 for(const f of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,f)),id=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(id!=='4803f393')continue;
  const all=P.streams(raw);
  for(const [k,b] of Object.entries(all)){
   if(!/(?:^|\/)Config-\d+$/.test(k))continue;
   const q=Buffer.from(b), mirror=Buffer.from(all[k+'-ResolvedFeatures']);
   const get=(m)=>{
    const x=mirror.indexOf(m);
    if(x<6||mirror.readUInt16LE(x-6)!==65535||mirror.readUInt16LE(x-2)!==m.length)return null;
    return mirror.readUInt16LE(x+m.length)&0x7fff;
   };
   const nodeClass=get('moCommentsFolder_c');
   if(nodeClass===null||nodeClass<3)throw Error('missing feature node class');
   const initial=nodeClass-2;
   const R=new Reader(q,initial,{});R.legacy=false;R.saveCode=16000;
   let e=null;
   try{R.object('part');}catch(err){e=err.message;}
   if(e!=='checked code-16000 model body')throw Error(e);
   const cls=[...R.classes].map(([i,v])=>[i,v.name]);
   out.push([id,k,q.length,mirror.readUInt32LE(0),cls,[initial,nodeClass],R.modelPreamble,R.modelBodyEnd,R.modelComponentEnd]);
  }
 }
}
console.log(JSON.stringify({rows:out.sort()},null,2));
