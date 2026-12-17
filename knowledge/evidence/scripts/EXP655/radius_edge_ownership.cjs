'use strict';
// EXP-655. Follow the annotation edge to the owning fillet's input list.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const {Reader,READ}=require('../EXP079/archive.js');
require('../EXP079/classes.js');
const {readConfig0}=require('../EXP079/config0.js');

const [root,maps,indexFile,reader,geometry]=process.argv.slice(2).map(x=>path.resolve(x));
const {streams}=require(path.join(reader,'src/parasolid/partition.js'));
const heads=new Map(JSON.parse(fs.readFileSync(indexFile,'utf8')).map(row=>[row[0].slice(0,8)+':'+row[1],new Map(row[2])]));
const wanted=new Map(), done=new Set(), rows=[], counts={};
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const [d,i,code,a,p,m] of JSON.parse(execFileSync('xz',['-dc',geometry],{maxBuffer:5e6})).records){
  if(!m.isCentre)continue;
  const key=d+':'+i, list=wanted.get(key)??new Map();
  list.set(a,p);
  wanted.set(key,list);
}

function resolve(r,o){
  return o?.ref===undefined?o??null:r.objects.get(o.ref)??null;
}
function walk(r,root,filter){
  const seen=new Set(), out=[];
  function visit(x){
    const o=resolve(r,x);
    if(!o||typeof o!=='object'||seen.has(o))return;
    seen.add(o);
    if(filter(o)){out.push(o);return;}
    for(const o1 of Object.values(o)){
      if(Array.isArray(o1))for(const v of o1)visit(v);
      else if(o1&&typeof o1==='object')visit(o1);
    }
  }
  visit(root);
  return out;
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
  for(let i=0;i<n;i++){
    const o=r.object('top');
    if(o&&!o.class)throw Error('top-level object reference');
    top.push(o);
  }
  if(b.length-r.p!==0&&(b.length-r.p!==2||b.readUInt16LE(r.p)!==0))throw Error('archive did not close');
  return {r,top};
}

const baseCompEdge=READ.moCompEdge_c;
READ.moCompEdge_c=(r,o)=>{
  const from=r.p;
  baseCompEdge(r,o);
  if(o.edge?.ref!==undefined){
    const tagAt=r.p-64;
    if(tagAt>=from&&r.b.readUInt16LE(tagAt)===o.edge.ref)o.edgeTagAt=tagAt;
  }
};
for(const dir of ['test files new','test files original','test files online']){
  const base=path.join(root,dir);
  for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
    const bytes=fs.readFileSync(path.join(base,rel)), hash=createHash('sha256').update(bytes).digest('hex');
    const d=hash.slice(0,8);
    if(done.has(d)||![...wanted.keys()].some(k=>k.startsWith(d+':')))continue;
    done.add(d);
    const catalog=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,hash+'.json.gz'))));
    const all=streams(bytes);
    for(const s of catalog.streams){
      const key=d+':'+s.id, selected=wanted.get(key);
      if(!selected)continue;
      add('pairedArchives');
      const verifiedHead=heads.get(key);
      if(!verifiedHead){add('missingIndependentIndex');continue;}
      let parsed;
      try{parsed=open(all,s.name);}
      catch{add('archiveStopped');continue;}
      const {r,top}=parsed;
      const b=r.b;
      add('closedArchives');
      for(const owner of top.filter(o=>o?.class==='Fillet_c')){
        const radiusItems=walk(r,owner.radii,o=>o.class==='edgeRadiusObject_c');
        const input=walk(r,owner.edges,o=>o.class==='moEdgeRef_c');
        for(const item of radiusItems){
          const display=resolve(r,item.dim), handle=resolve(r,display?.handle), radius=resolve(r,handle?.dim);
          if(display?.class!=='moDisplayRadialDim_c'||handle?.class!=='moFeatureDimHandle_c'
              ||radius?.class!=='ThreeDRadiusDim_c'||!selected.has(radius.at))continue;
          const param=resolve(r,radius.param);
          const expected=selected.get(radius.at);
          const v=param.end-8;
          const scalarMatches=param.class==='moLengthParameter_c'&&v===expected;
          const ownerVerified=verifiedHead.get(owner.node?.at)===owner.id;
          const component=resolve(r,display.edge), edge=resolve(r,component?.edge);
          if(!edge||component?.class!=='moCompEdge_c'||edge.class!=='moEdgeRef_c')continue;
          const sameObject=input.includes(edge);
          const sameKey=input.filter(e=>e.tag===edge.tag&&e.key.length===2&&e.key.every((x,j)=>x===edge.key[j]));
          const sourceIds=walk(r,edge.rep,q=>q.class==='moFR_c').map(q=>q.feature);
          const sourceInTree=top.filter(o=>o?.id!==undefined&&sourceIds.includes(o.id)
            &&o.at<owner.at&&verifiedHead.get(o.node?.at)===o.id);
          const body=classBody(b,edge.at);
          const wordAt=body+16;
          const shifts=[-2,2].filter(x=>b.readUInt32LE(wordAt+x)===edge.tag).length;
          add('typedRadiusRecords');
          add('scalarMatchesIndependentOffset',Number(scalarMatches));
          add('ownerMatchesIndexedFillet',Number(ownerVerified));
          add('sameSourceKey',Number(sameKey.length===1));
          add('sameEarlierArchiveObject',Number(sameObject));
          add('clonedReferenceWithSameKey',Number(!sameObject&&sameKey.length===1));
          add('indexedEarlierSource',Number(sourceInTree.length===1));
          add('shiftedTagMatches',shifts);
          if(sameObject)add('exactShortReferencePosition',Number(component.edgeTagAt!==undefined));
          rows.push([d,s.id,catalog.version,radius.at,v,owner.at,owner.id,edge.at,edge.index,edge.tag,
                     sameKey.map(e=>e.at),component.edgeTagAt??null,sourceInTree.map(o=>[o.at,o.id,o.class]),
                     scalarMatches,ownerVerified,sameObject,shifts]);
        }
      }
    }
  }
}
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,rows},null,2));
