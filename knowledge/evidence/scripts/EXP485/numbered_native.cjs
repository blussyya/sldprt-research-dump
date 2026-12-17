'use strict';
// EXP-485. Check saved numbered points without using display data to select a native body.
const fs=require('fs'),path=require('path'),zlib=require('zlib'),crypto=require('crypto');
const [root,reader,ranges,part,parts]=process.argv.slice(2);
const P=require(path.join(path.resolve(reader),'src/parasolid/partition'));
const D=require(path.join(path.resolve(reader),'src/display'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
function* visit(dir){
 for(const e of fs.readdirSync(dir,{withFileTypes:true})){
  const p=path.join(dir,e.name);
  if(e.isDirectory())yield* visit(p);
  else if(/\.sldprt$/i.test(e.name))yield p;
 }
}
const by=new Map();
for(const q of JSON.parse(zlib.gunzipSync(fs.readFileSync(ranges)))){
 if(!by.has(q[0]))by.set(q[0],[]);
 by.get(q[0]).push(q);
}
const keys=x=>x.join('|'),narrow=x=>x.map(Math.fround);
const inc=(d,key,x=1)=>d[key]=(d[key]||0)+x;
for(const [i,p] of [...visit(path.resolve(root))].sort().entries()){
 if(i%Number(parts)!==Number(part))continue;
 const raw=fs.readFileSync(p),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(!by.has(sha))continue;
 const rows=by.get(sha),report={sha,code:rows[0][2],counts:{}},g=report.counts;
 try{
  const all=P.streams(raw,codec);
  const ds=Object.entries(all).filter(([k])=>/(?:^|\/)(?:DisplayLists)$/i.test(k));
  if(ds.length!==1)throw Error('display source');
  const b=Buffer.from(ds[0][1]),refs=new Map(),pos=new Map(),have=[];
  const legacy=!raw.subarray(0,4).compare(Buffer.from([0xd0,0xcf,0x11,0xe0]));
  const faces=D.extractDisplayLists(b,legacy).faces;
  const facePoints=faces.map(f=>{
   const points=new Set();
   for(let i=0;i<f.vertices.length;i+=3)points.add(keys(f.vertices.subarray(i,i+3)));
   return points;
  });
  function precedingFace(a){
   let lo=0,hi=faces.length;
   while(lo<hi){const m=(lo+hi)>>>1;if(faces[m].geometryEnd<=a)lo=m+1;else hi=m;}
   return lo-1;
  }
  let fi=-1;
  for(const [d,stream,c,a,q,z,n] of rows){
   if(b.readUInt32LE(a)!==n||b.readUInt32LE(a+4)!==0||q!==a+8+28*n)throw Error('range');
   fi=precedingFace(a);
   inc(g,'tables');inc(g,'records',n);
   for(let x=a+8;x<q;x+=28){
    const id=b.readUInt32LE(x),p=[b.readDoubleLE(x+4),b.readDoubleLE(x+12),b.readDoubleLE(x+20)];
    const key=keys(p);
    if(!refs.has(id))refs.set(id,new Set());
    refs.get(id).add(key);
    if(!pos.has(key))pos.set(key,new Set());
    pos.get(key).add(id);
    if(p.every(x=>x===0)){inc(g,'zeros');continue;}
    have.push([id,p]);inc(g,'nonzero');
    const f=keys(narrow(p));
    if(fi>=0){
     inc(g,'rowsWithPrecedingFace');
     if(facePoints[fi].has(f))inc(g,'inPrecedingFace');
     if(fi+1<faces.length){
      inc(g,'rowsWithFollowingFace');
      if(facePoints[fi+1].has(f))inc(g,'inFollowingFace');
     }
     if(fi>=1){
      inc(g,'rowsWithTwoEarlierFaces');
      if(facePoints[fi-1].has(f))inc(g,'inSecondPrecedingFace');
     }
    }
   }
  }
  inc(g,'distinctIDs',refs.size);inc(g,'distinctPositions',pos.size);
  for(const [id,x] of refs){if(x.size>1){inc(g,'idChangesPoint');if(x.has('0|0|0'))inc(g,'idHasEmptyAndPoint');}}
  for(const [x,ids] of pos)if(ids.size>1&&x!=='0|0|0')inc(g,'pointHasMoreIDs');
  const native=Object.fromEntries(Object.entries(all).filter(([name])=>
   /(?:^|\/)Header2$|(?:^|\/)Config-\d+-(?:Partition|ModelHeader|FeatureBodies\/LocalBodies)$/.test(name)
  ));
  const cfg=P.extractPrimary(raw,native,codec);
  if(cfg.candidates.length!==1&&cfg.chosenBy!=='Header2')throw Error('ambiguous partition');
  const parsed=P.assemble(native,cfg.name,codec,{}).parsed;
  if(parsed.error)throw Error('native parse');
  const lookup=new Map(parsed.nodes.map(x=>[x.index,x])), hidden=new Set(parsed.hidden);
  const ns=parsed.nodes.filter(n=>n.type===18).map(n=>{
   const v=n.values;
   return {id:v.node_id,section:v.section_node_id??v.node_id,index:n.index,owner:v.owner,p:lookup.get(v.point)?.values?.pvec};
  }).filter(n=>Array.isArray(n.p)&&n.p.length===3&&!hidden.has(n.owner));
  if(!ns.length)throw Error('no native vertices');
  const exact=new Map(),single=new Map();
  for(const x of ns){
   let e=keys(x.p),s=keys(narrow(x.p));
   if(!exact.has(e))exact.set(e,[]);
   if(!single.has(s))single.set(s,[]);
   exact.get(e).push(x);single.get(s).push(x);
  }
  inc(g,'nativePoints',ns.length);
  const bodyIDs=new Map();
  const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
  for(const [id,p] of have){
   const ix=exact.get(keys(p))||[],fx=single.get(keys(narrow(p)))||[];
   inc(g,'nativeCompared');
   if(ix.length){
    inc(g,'exactNativePoint');
    if(ix.some(n=>n.id===id))inc(g,'sameNativeID');
    if(ix.some(n=>n.section===id))inc(g,'sameSectionID');
    if(ix.some(n=>n.index===id))inc(g,'sameNodeIndex');
    if(ix.some(n=>n.id===id+1))inc(g,'nativeIDPlusOne');
   }
   let nearest=ix.length?0:Infinity;
   if(!ix.length){for(const q of fx.length?fx:ns)nearest=Math.min(nearest,dist(p,q.p));}
   if(single.has(keys(narrow([p[0]+.001,p[1],p[2]]))))inc(g,'shiftedXOneMillimetreF32');
   if(nearest<=1e-12)inc(g,'nativeWithin1pm');
   if(nearest<=1e-9)inc(g,'nativeWithin1nm');
   if(nearest<=1e-7)inc(g,'nativeWithin100nm');
   if(nearest<=1e-6)inc(g,'nativeWithin1um');
   g.maxNearest=Math.max(g.maxNearest||0,nearest);
   if(nearest>0&&fx.length)g.maxNonExactF32=Math.max(g.maxNonExactF32||0,nearest);
   const owners=new Set(fx.map(q=>q.owner));
   if(owners.size===1&&lookup.get([...owners][0])?.type===12){
    inc(g,'singleBodyF32Rows');
    const key=String([...owners][0])+'|'+id;
    if(!bodyIDs.has(key))bodyIDs.set(key,new Set());
    bodyIDs.get(key).add(keys(p));
   }
   if(fx.length){
    inc(g,'f32NativePoint');
    if(fx.some(n=>n.id===id))inc(g,'sameF32NativeID');
   }
  }
  inc(g,'uniqueBodyIDs',bodyIDs.size);
  for(const x of bodyIDs.values())if(x.size>1)inc(g,'bodyIDChangesPoint');

 }catch(err){report.error=err.message;}
 console.log(JSON.stringify(report));
}
