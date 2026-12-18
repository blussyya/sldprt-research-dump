'use strict';
const fs=require('node:fs'),p=require('node:path');
const {createRequire}=require('node:module');
const vm=require('node:vm');

const code=Number(process.argv.pop());
const input=p.resolve(process.argv.pop());
process.env.CONTEXT_INPUT=input;
process.env.REPLAY_CODE=String(code);
if(![9000,11000].includes(code))throw Error('pass save code 9000 or 11000');
const path=require.resolve(code===9000
 ? '../EXP756/replay_legacy_document_objects.cjs'
 : '../EXP755/replay_document_objects.cjs');
let src=fs.readFileSync(path,'utf8');
function patch(old,text){
 if(src.split(old).length!==2)throw Error('archive reader changed at '+old);
 src=src.replace(old,()=>text);
}
patch("const data=p.join(__dirname,'earlier-reference-offsets.json');","const data=process.env.CONTEXT_INPUT;");
patch("for(const row of JSON.parse(fs.readFileSync(data,'utf8'))){","for(const row of JSON.parse(fs.readFileSync(data,'utf8')).filter(x=>x[2]===Number(process.env.REPLAY_CODE))){");
const readers=String.raw`
READ.moSimpleEdgeIdRep_c=(r,o)=>{
 if(!r.checkedPrelude||![9000,11000].includes(r.saveCode))throw Error('unchecked simple edge representation');
 const a=r.p;
 if(r.object('simple edge context')!==null)throw Error('simple edge context around '+a);
 o.fr=r.object('simple edge feature');
 if(o.fr?.class!=='moFR_c'||o.fr.at!==a+2)throw Error('simple edge feature around '+a);
 o.word=r.u32();
 if(r.p-a!==18)throw Error('simple edge body width around '+a);
 r.simpleEdges??=[];
 r.simpleEdges.push([o.index,o.at,r.p,o.fr.index,o.fr.ext?.ref??o.fr.ext?.index,o.fr.feature]);
};
function readLaterNamedFaces(r,wanted){
 const face=[...r.classes].find(([i,k])=>k.name==='moCompFace_c');
 if(!face)throw Error('missing prior named face class');
 const tag=Buffer.alloc(2);tag.writeUInt16LE(0x8000|face[0]);
 r.extraFaces=[];
 for(let j=0;j<8&&!r.objects.has(wanted);j++){
  const a=r.p,b=r.b.indexOf(tag,a);
  if(b<a||b-a>1200)throw Error('unchecked gap before named face');
  none(r,a,b);
  r.p=b;
  r.configNamedBody=true;
  let o;
  try{o=r.object('later named part face');}
  finally{r.configNamedBody=false;r.extraFaces.push([a,b,r.p,r.next,o?.index??null]);}
  if(o?.class!=='moCompFace_c')throw Error('expected later named face');
 }
}
`;
patch('const want=new Map()',readers+'const want=new Map()');
const open="try{Replay.object('configuration root');}catch(e){err=e.message;}";
patch(open,`try{
 Replay.object('configuration root');
 for(const slot of [...new Set(relevant.map(x=>x[5]))].sort((a,b)=>a-b)){if(!Replay.objects.has(slot))readLaterNamedFaces(Replay,slot);}
}catch(e){err=e.message;}`);
if(code===9000){
 patch('if(arr.length!==3)','if(![2,3].includes(arr.length))');
 patch('none(r,r.p,first);',`
  // The six bounded f64s occupy bytes 25 through 72 of the plane body.
  for(let j=0;j<6;j++){
   const value=r.b.readDoubleLE(r.p+25+8*j);
   if(!Number.isFinite(value)||Math.abs(value)>1000)throw Error('plane prefix value');
  }
  none(r,r.p+73,first);
 `);
 patch('r.class,r.at,r.end])]);','r.class,r.at,r.end]),Replay.simpleEdges??[],Replay.extraFaces??[]]);');
}else{
 patch('unitChildren,component]);','unitChildren,component,Replay.simpleEdges??[],Replay.extraFaces??[]]);');
}
if(code===9000){
 patch("if(!observedNodes||obj.class!=='moExtObject_c')throw Error('unverified typed document object');","if(!observedNodes||obj.class!=='moExtObject_c')continue;");
 patch("if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')throw Error('copied feature class');","if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')continue;");
}else{
 patch("if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')throw Error('copied feature class');","if(Replay.classes.get(r[4]&0x7fff)?.name!=='moFR_c')continue;");
 patch("if(!independentlyTypedComponent)throw Error('component class is not the feature archive class');","if(!independentlyTypedComponent)continue;");
}
const nested=String.raw`
const densityLayout=READ.moDensityUnits_c;
READ.moDensityUnits_c=(r,o)=>{
 if(!r.checkedPrelude||![9000,11000].includes(r.saveCode))return densityLayout(r,o);
 const start=r.p,d=r.bytes(62),f=r.bytes(5);
 if(!Number.isFinite(d.readDoubleLE(8))||f[4]>1)throw Error('density header flags');
 if(f[4]===1){
  o.units=r.object('density length unit');
  if(o.units?.class!=='moLengthUserUnits_c')throw Error('nested density length unit');
 }
 const stop=marked(r,'moFloatNumberUserUnits_c'),rest=stop-r.p;
 if(![0,6].includes(rest))throw Error('density trailing width '+rest+' around '+r.p);
 o.tail=r.bytes(rest);
 r.densities??=[];
 r.densities.push([start,r.p,f[4],o.units?.index??null]);
};
`;
patch('const want=new Map()',nested+'const want=new Map()');
if(code===11000){
 patch("if(arr.length!==3)","if(![3,4].includes(arr.length))");
 patch("if(o.unit.index!==44)throw Error('unexpected component index '+o.unit.index+' around '+r.p);","if(!o.unit.index)throw Error('missing unit component index');");
}
patch('Replay.extraFaces??[]]);',`Replay.extraFaces??[],
 [...Replay.classes].filter(([i,o])=>o.name==='moFR_c').map(([i])=>i)]);`);
vm.compileFunction(src,['require','__dirname'])(createRequire(path),p.dirname(path));
