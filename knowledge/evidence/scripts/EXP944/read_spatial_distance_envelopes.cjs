'use strict';

// EXP-944. Locate the typed point and plane objects without assigning a target plane.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader,root,maps,independent]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition'));
const CL=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
const D=CL('sgPoint3DPlaneDist'),L=CL('sg3DPlaneHandle'),C=CL('sg3DCylinderHandle');
const next=b=>b.readUInt16LE(0)>=0x8000&&b.readUInt16LE(0)<65535;
const zero=n=>Buffer.alloc(n),doc=Buffer.from('0000000000000040ffffffff','hex');
const suffix=Buffer.from('01000300010000000000','hex'),mark=Buffer.from('fffeff','hex');
const old=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(__dirname,'../EXP447/rows.json.gz'))));
const versions=new Map(old.map(([id,h,c])=>[h,{id,code:c}]));
const seen=new Set(),out=[],limits={};
function count(k){limits[k]=(limits[k]??0)+1;}
function offsets(b,w){
 const a=[];
 for(let q=b.indexOf(w);q>=0;q=b.indexOf(w,q+w.length))a.push(q);
 return a;
}
function collect(bytes,code,source,ids){
 const h=createHash('sha256').update(bytes).digest('hex');
 if(seen.has(h))return;
 seen.add(h);count(source+'Parts');
 const s=P.streams(bytes);
 for(const name of Object.keys(s)){
  if(!name.endsWith('ResolvedFeatures'))continue;
  const b=Buffer.from(s[name]),lengths=code>=7000?12:8;
  const save={file:h,code,source,stream:ids?.get(name)??null};
  const d=offsets(b,D),pl=offsets(b,L),cy=offsets(b,C);
  if(!d.length&&!pl.length&&!cy.length)continue;
  const linked=new Set(),points=[],planes=[],cylinders=[];
  for(const a of d){
   const rb=a+D.length,str=b.indexOf(mark,rb);
   if(str!==rb+8){
    points.push({start:a,checked:false,reason:'nameOffset',at:str-rb});continue;
   }
   const end=str+4+b[str+3]*2;
   const label=b.toString('utf16le',str+4,end);
   if(!(/^D\d+$/.test(label)&&b.subarray(end,end+12).equals(doc))){
    points.push({start:a,checked:false,reason:'parameterPrefix'});continue;
   }
   const width=code<6000?14:code<10000?18:22;
   const v=end+width,point=v+43,e=point+lengths,distance=b.readDoubleLE(v);
   assert(Number.isFinite(distance));
   const words=b.subarray(point,e);
   const ok=next(words)&&words.readInt32LE(4)===-1&&(! (code>=7000) || words.readUInt32LE(8)===0);
   const exact=ok&&b.subarray(e,e+L.length).equals(L);
   if(exact)linked.add(e);
   points.push({start:a,checked:exact,body:rb,name:label,scalar:v,scalarWidthAfterName:width,
                quantity:distance,namedWord:b.readUInt32LE(v+11),point,pointSlot:b.readUInt16LE(point+2),plane:e,
                shifted:[-2,2].map(x=>b.subarray(e+x,e+x+L.length).equals(L))});
  }
  for(const a of pl){
   const q=a+L.length,marker=b.readInt32LE(q+2);
   const x=q+(code>=7000?10:6),variant=b.readUInt16LE(q);
   if(marker!==-1){
    planes.push({start:a,checked:false,reason:'prefixSentinel'});continue;
   }
   if(code>=7000)assert.equal(b.readUInt32LE(q+6),0);
   if(b.subarray(x,x+suffix.length).equals(suffix)){
    planes.push({start:a,body:q,variant,linked:linked.has(a),form:'tuple',end:x+suffix.length});
   }else if(next(b.subarray(x))&&b.readInt32LE(x+4)===-1){
    planes.push({start:a,body:q,variant,linked:linked.has(a),form:'shortHandle',end:x+8,
                 slot:b.readUInt16LE(x+2)});
   }else{
    planes.push({start:a,body:q,variant,linked:linked.has(a),form:'unknown'});
   }
  }
  for(const a of cy){
   const q=a+C.length,x=q+(code>=7000?10:6),variant=b.readUInt16LE(q);
   cylinders.push({start:a,variant,sentinel:b.readInt32LE(q+2)===-1,nextShort:next(b.subarray(x)),
                   nextTagOffset:x,body:q});
  }
  out.push({...save,points,planes,cylinders});
 }
}
for(const folder of ['new','original','online']){
 const dir=p.join(root,'test files '+folder);if(!fs.existsSync(dir))continue;
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(b).digest('hex');
  const i=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  collect(b,i.version,'original',new Map(i.streams.map(o=>[o.name,o.id])));
 }
}
for(const f of fs.readdirSync(independent).filter(x=>/\.sldprt$/i.test(x)).sort()){
 const b=fs.readFileSync(p.join(independent,f)),h=createHash('sha256').update(b).digest('hex'),v=versions.get(h);
 assert(v);collect(b,v.code,'independent',null);
}
out.sort((a,b)=>a.file.localeCompare(b.file)||(a.stream??0)-(b.stream??0));
console.log(JSON.stringify({limits,rows:out},null,2));
