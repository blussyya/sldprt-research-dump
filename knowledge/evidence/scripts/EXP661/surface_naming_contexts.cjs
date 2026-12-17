'use strict';
// Resolve the surface naming context as a typed archive object.
// EXP-655. Follow the annotation edge to the owning fillet's input list.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const {Reader,READ}=require('../EXP079/archive.js');
require('../EXP079/classes.js');
const {readConfig0}=require('../EXP079/config0.js');

const [root,maps,indexFile,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const {streams}=require(path.join(reader,'src/parasolid/partition.js'));
const ids=new Map(JSON.parse(fs.readFileSync(indexFile,'utf8')).map(r=>[r[0]+':'+r[1],new Map(r[2])]));
const done=new Set(), rows=[], counts={}, byClass={};
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
function resolve(r,o){
  return o?.ref===undefined?o??null:r.objects.get(o.ref)??null;
}
function classBody(b,p){
  const tag=b.readUInt16LE(p);
  if(tag===65535)return p+6+b.readUInt16LE(p+4);
  return p+(tag===0x7fff?6:2);
}
function open(all,name){
  const b=Buffer.from(all[name]), legacy=b.readUInt16LE(2)===65535, pre={};
  for(const [cls,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
    const at=b.indexOf(cls);
    if(at<0)continue;
    const word=b.readUInt16LE(at+cls.length);
    if(word&0x8000)pre[word&0x7fff]=role;
  }
  const previous=legacy?readConfig0(Buffer.from(all[name.replace(/-ResolvedFeatures$/,'')])):null;
  if(legacy&&!previous?.end)throw Error('Config-0 archive incomplete');
  const r=new Reader(b,legacy?previous.next:b.readUInt32LE(0),pre);
  r.legacy=legacy;r.p=legacy?0:4;
  const n=r.count(), top=[];
  let complete=false;
  try{for(let i=0;i<n;i++){
    const o=r.object('top');
    if(o&&!o.class)throw Error('top-level object reference');
    top.push(o);
  }
  if(b.length-r.p!==0&&(b.length-r.p!==2||b.readUInt16LE(r.p)!==0))throw Error('archive did not close');
  complete=true;}catch{}
  return {r,top,complete};
}

for(const dir of ['test files new','test files original','test files online']){
  const base=path.join(root,dir);
  for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
    const bytes=fs.readFileSync(path.join(base,rel)), hash=createHash('sha256').update(bytes).digest('hex');
    const d=hash.slice(0,8);
    if(done.has(d))continue;
    done.add(d);
    const catalog=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,hash+'.json.gz'))));
    const all=streams(bytes);
    for(const s of catalog.streams){
      const selected=ids.get(hash+':'+s.id);
      if(!selected?.size)continue;
      add(counts,'indexedStreams');
      add(counts,'indexedFeatureNodes',selected.size);
      let parsed;
      try{parsed=open(all,s.name);}
      catch{add(counts,'archiveStopped');continue;}
      const {r,complete}=parsed, b=r.b;
      add(counts,complete?'closedArchives':'partialArchives');
      add(counts,complete?'featureNodesInClosedArchives':'featureNodesInPartialArchives',selected.size);

      for(const o of r.objects.values()){
        if(!o.end||!o.class.endsWith('SurfIdRep_c')&&!o.class.endsWith('SurfIdRep2_c')||!('ctx' in o))continue;
        const p=classBody(b,o.at), w=b.readUInt16LE(p), c=byClass[o.class]??={};
        const target=resolve(r,o.ctx), feature=resolve(r,o.fr);
        const nil=o.ctx===null&&w===0;
        const back=target?.index===w&&target.at<o.at&&target.end!==undefined;
        const earlier=back&&target.end<=o.at;
        const enclosing=back&&o.end<=target.end;
        const sameOwner=target?.node?.at!==undefined&&selected.get(target.node.at)===target.id;
        const inline=target?.at===p&&target?.end>p;
        const form=nil?'null':enclosing?'enclosing':earlier?'earlier':inline?'inline':'unresolved';
        const next=nil||earlier||enclosing?p+2:inline?target.end:null;
        const recordedFeature=feature?.class==='moFR_c'&&feature?.feature!==undefined;
        for(const q of [counts,c]){
          add(q,'typedContextObjects');
          add(q,'forms.'+form);
          add(q,'targetClass.'+(target?.class??'null'));
          add(q,'withOrderedSourceFeature',Number(recordedFeature&&feature.at===next));
          add(q,'withSourceFeature',Number(recordedFeature));
          if(earlier||enclosing){
           add(q,'shiftedExactContext',[-2,2].filter(j=>b.readUInt16LE(p+j)===w).length);
           add(q,'contextTargetAgreesWithKeywords',Number(sameOwner));
           add(q,'sourceIDDiffersFromContextOwner',Number(recordedFeature&&feature.feature!==target.id));
          }
        }
        if(form==='earlier'||form==='enclosing'||form==='inline'||form==='null'){
          rows.push([d,s.id,catalog.version,p,o.class,form,w,target?.at??null,target?.class??null,
                     feature?.feature??null,feature?.class??null,complete,sameOwner,target?.id??null,
                     feature?.at===next]);
        }
      }
    }
  }
}
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,byClass,rows},null,2));
