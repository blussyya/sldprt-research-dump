'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm');
const file=p.resolve(__dirname,'../EXP782/replay_old_config_and_local_document.cjs');
let source=fs.readFileSync(file,'utf8');
function replace(a,b){
 if(source.split(a).length!==2)throw Error('legacy replay source changed');
 source=source.replace(a,b);
}
const entry='READ.moCutListFolder_c=';
const scan='for(const dir';
const begin=source.indexOf(entry),end=source.indexOf(scan);
if(begin<0||end<=begin||source.indexOf(entry,begin+1)>=0||source.indexOf(scan,end+1)>=0)
 throw Error('legacy replay structure changed');
const continuation=String.raw`READ.moCutListFolder_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked cut-list family');
 oldFeature(r,o);
 const from=r.p,z=r.b.indexOf(decl('moCompSolidBody_c'),from);
 if(z-from!==14)throw Error('legacy cut-list body prelude '+(z-from));
 checkNoObjects(r,from,z-4);r.p=z-4;
 const count=r.b.readUInt16LE(r.p+2);
 if(count!==1||r.classes.get(r.b.readUInt16LE(r.p)&0x7fff)?.name!=='suObList')
  throw Error('legacy cut-list body list');
 o.bodies=r.object('legacy cut-list body list');
 const start=r.p,n=r.u32();
 if(n!==7)throw Error('legacy cut-list atom-word count');
 const atoms=Array.from({length:n},()=>r.u32());
 if(new Set(atoms).size!==n||atoms.some(x=>x<101||x>111))throw Error('legacy cut-list atom-word values');
 const end=r.p;
 checkNoObjects(r,r.p,r.p+26);
 r.bytes(26);
 const propHead=r.p,pcount=r.u32(),props=[];
 if(pcount!==16)throw Error('legacy cut-list property count');
 for(let j=0;j<pcount;j++){
  const a=r.p;
  const readName=()=>{
   if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('legacy property CString at '+r.p);
   return r.str();
  };
  const name=readName(),type=readName(),expression=readName();
  if(!name||!type)throw Error('empty legacy property key/type');
  const flag=r.u32(),word=r.u32();
  if(flag>16||(word!==0xffffffff&&word>255))throw Error('legacy property fields');
  const value=readName(),z=r.p;
  r.bytes(12);
  props.push([a,z,flag,word,expression.startsWith('"SW-'),value.length]);
 }
 const owner=r.object('legacy cut-list named owner');
 if(owner?.class!=='moCompFeature_c'||owner.feature!==80)throw Error('legacy cut-list named owner');
 const tail=r.p;
 checkNoObjects(r,tail,tail+35);r.bytes(35);
 r.cutListProof=[start,end,atoms,propHead,pcount,props,owner.at,owner.end,owner.feature,owner.stamp,tail,r.p];

};
READ.moThinClosingSurfIdRep_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)throw Error('unchecked thin surface naming family');
 o.context=r.object('legacy thin closing context');
 if(o.context!==null)throw Error('unexpected thin closing context');
 o.link=r.object('legacy thin closing feature link');
 if(o.link?.class!=='moFR_c'||o.link.ext?.class!=='moExtObject_c'||o.link.feature!==80)
  throw Error('thin closing source identity');
 r.closingLink=[o.at,o.index,o.link.at,o.link.index,o.link.end,o.link.feature,o.link.stamp,
                o.link.ext.at,o.link.ext.end,o.link.ext.index,o.link.ext.config,
                o.link.ext.h.map(q=>[q.ref,r.objects.get(q.ref)?.class??null])];
 o.tag=[r.u32(),r.u32()];
 o.child=r.object('legacy thin closing child');
 if(o.child?.class!=='moUnBendSurfIdRep_c')throw Error('legacy thin closing surface child');

};

function sourceOf(r,o){
 o.context=r.object('legacy formed surface context');
 if(o.context!==null)throw Error('legacy formed surface non-null context');
 o.link=r.object('legacy formed surface source');
 if(o.link?.class!=='moFR_c')throw Error('legacy formed surface reference type');
 const j=o.link.ext?.ref??o.link.ext?.index;
 if(r.objects.get(j)?.class!=='moExtObject_c')throw Error('legacy formed surface document slot');
}
READ.moUnBendSurfIdRep_c=(r,o)=>{
 sourceOf(r,o);
 o.selectors=[r.u32(),r.u32()];
 if(o.selectors[0]>1||o.selectors[1])throw Error('unknown legacy unbend selector shape');
};
READ.moBendEndSurfIdRep_c=(r,o)=>{
 sourceOf(r,o);
 o.selectors=[r.u32(),r.u32()];
 o.child=r.object('legacy bend-end child');
 if(o.child!==null&&o.child?.class!=='moUnBendSurfIdRep_c')throw Error('unknown legacy bend-end child');
};
const docOlder=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return docOlder(r,o);
 o.h=[r.object('old feature document path'),r.object('old feature document title')];
 if(o.h.some(v=>!v?.ref||r.objects.get(v.ref)?.class!=='moCStringHandle_c'))throw Error('unchecked legacy document handle');
 if(![2,3].includes(r.u8())||r.u16())throw Error('legacy feature document header');
 o.stamp=r.u32();
 o.spacer=r.bytes(17);
 o.configStart=r.p;
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('old feature document configuration string');
 o.config=r.str();o.configEnd=r.p;
 o.rest=r.bytes(12);
};

const seen=new Set();

const previousSolidFolder=READ.moSolidBodyFolder_c;
READ.moSolidBodyFolder_c=(r,o)=>{
 if(r.saveCode!==7000||!r.featureArchive7000)return previousSolidFolder(r,o);
 previousSolidFolder(r,o);
 if(!o.body?.ref||r.objects.get(o.body.ref)?.class!=='moCutListFolder_c')
  throw Error('unchecked solid folder body-list reference');
 const at=r.p;const env=r.object('legacy solid folder environment');
 if(!env?.ref||r.objects.get(env.ref)?.class!=='moEnvFolder_c')throw Error('legacy solid folder environment reference');
 r.bodyFolderSuffix=[at-2,r.p,o.body.ref,env.ref];
};
`;
source=source.slice(0,begin)+continuation+source.slice(end);
replace("if(e.message!=='checked first feature-local document'||!R.closingLink)throw e;\n     break;","throw e;");
replace("for(let i=0;i<count;i++){\n    const at=R.p;","for(let i=0;i<8;i++){\n    const at=R.p;");
replace("if(top.length!==7||R.p!==2720)throw Error('legacy feature prelude');",
        "if(top.length!==8||R.p!==7128||!R.b.subarray(R.p,R.p+19).equals(decl('moEqnFolder_c')))throw Error('legacy cut-list and solid-body end');");
replace("localConfig:[doc.configStart,doc.configEnd],localTag:tag",
        "localConfig:[doc.configStart,doc.configEnd],localTag:tag,cutList:R.cutListProof,bodyFolderSuffix:R.bodyFolderSuffix,"+
        "surfaceRefs:[...R.objects.values()].filter(x=>x.at>2400&&x.class?.endsWith('SurfIdRep_c'))"+
        ".map(x=>[x.at,x.end??null,x.index,x.class,x.link?.feature??null,x.selectors??x.tag??null])");
vm.compileFunction(source,['require','__dirname'],{filename:file})
  (require('node:module').createRequire(file),p.dirname(file));
