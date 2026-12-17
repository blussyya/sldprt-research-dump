'use strict';
// EXP-652. Check the two radius placement triples against STEP geometry.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {execFileSync}=require('node:child_process');
const {createHash}=require('node:crypto');

const [root,maps,reader,ranges,listing,steps]=process.argv.slice(2).map(x=>path.resolve(x));
const {streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {readBrep}=require(path.join(reader,'src/step/read.js'));

const sources=new Map(), seen=new Set(), counts={}, byCode={}, records=[];
const centreParts=new Set(), axisParts=new Set();
const add=(obj,key,n=1)=>{obj[key]=(obj[key]??0)+n;};
for(const [part,stream,fields] of JSON.parse(execFileSync('xz',['-dc',ranges],{maxBuffer:5e6}))){
  const scalar=fields.find(row=>row[2]==='radiusMetres');
  if(!scalar)continue;
  const key=part+':'+stream, choices=sources.get(key)??[];
  choices.push([fields[0][0],scalar[0]]);
  sources.set(key,choices);
}
const exportsByPart=listing.endsWith('/-')?null:new Map(
  fs.readFileSync(listing,'utf8').trim().split('\n').map(row=>{
    const columns=row.split('\t');
    return [columns[3],columns[1].replace(/\.sldprt$/i,'.step')];
  })
);

const T=1e-9; // metres
const dot=(a,b)=>a.reduce((n,x,k)=>n+x*b[k],0);
const sub=(a,b)=>a.map((x,k)=>x-b[k]);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const classTolerance='moDimTolerance_c';

function centreOffset(bytes,scalar,code){
  const tagAt=scalar+9;
  const tag=bytes.readUInt16LE(tagAt);
  const ordinary=code<10000?29:31;
  let body=null;
  if(tag===65535){
    const length=bytes.readUInt16LE(tagAt+4);
    if(bytes.subarray(tagAt+6,tagAt+6+length).toString('ascii')===classTolerance)
      body=tagAt+6+length;
  } else if(tag>=0x8000) body=tagAt+2;
  const width=code<10000?87:107;
  const tolerance=body!==null&&body+width<=bytes.length
    &&bytes.readDoubleLE(body+33)===1&&bytes.readDoubleLE(body+71)===1
    &&bytes.subarray(body+49,body+57).equals(Buffer.from('fffeff00fffeff00','hex'))
    &&(code<10000||bytes.subarray(body+93,body+105).equals(Buffer.from('fffeff00fffeff00fffeff00','hex')));
  return [ordinary+(tolerance?body-tagAt+width:0),Boolean(tolerance)];
}

function compare(bytes,scalar,code,model){
  const radius=bytes.readDoubleLE(scalar);
  const [offset,tolerance]=centreOffset(bytes,scalar,code);
  const p=scalar+offset;
  if(p+48>bytes.length)return null;
  const point=at=>[0,8,16].map(k=>bytes.readDoubleLE(at+k));
  const first=point(p), second=point(p+24);
  const duplicate=bytes.subarray(p,p+24).equals(bytes.subarray(p+24,p+48));
  const circles=[...model.edges.values()].map(e=>e.curve).filter(c=>c.type==='circle');
  const matching=circles.filter(c=>Math.abs(c.r-radius)<=T);
  const cylinders=model.faces.map(f=>f.surface).filter(c=>c.type==='cylinder'&&Math.abs(c.r-radius)<=T);
  const centres=matching.filter(c=>dist(c.c,first)<=T&&dist(c.c,second)<=T);
  const uniqueOrientations=centres.filter((c,j)=>!centres.slice(0,j).some(
    r=>Math.abs(Math.abs(dot(c.n,r.n))-1)<=1e-10
  ));
  const miss=centres.length?Math.min(...centres.map(c=>dist(c.c,first))):null;
  const shifted=[p-2,p+2].filter(j=>j>=0&&matching.some(c=>dist(c.c,point(j))<=T)).length;
  const otherRadius=circles.some(c=>Math.abs(c.r-radius)>T&&dist(c.c,first)<=T);
  const axis=cylinders.some(c=>{
    const d=sub(first,c.p),h=dot(d,c.a);
    return Math.hypot(...d.map((x,k)=>x-h*c.a[k]))<=T;
  });
  const nonzero=Math.hypot(...first)>1e-5;
  const isCentre=duplicate&&centres.length>0&&nonzero;
  const axisOnly=duplicate&&!isCentre&&axis&&nonzero;
  return {offset,tolerance,duplicate,nonzero,isCentre,axisOnly,
          matching:matching.length,cylinders:cylinders.length,
          orientations:uniqueOrientations.length,otherRadius,miss,shifted};
}

for(const folder of ['test files new','test files original','test files online']){
  const base=path.join(root,folder);
  for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
    const file=path.join(base,rel);
    const bytes=fs.readFileSync(file), sha=createHash('sha256').update(bytes).digest('hex');
    const d=sha.slice(0,8);
    if(seen.has(d)||![...sources.keys()].some(k=>k.startsWith(d+':')))continue;
    seen.add(d);
    const index=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,sha+'.json.gz'))));
    const step=exportsByPart?path.join(steps,exportsByPart.get(sha)??'-'):file.replace(/[^/]+$/,'model.step');
    if(!fs.existsSync(step)){add(counts,'partsWithoutStep');continue;}
    let model;
    try{model=readBrep(fs.readFileSync(step,'utf8'));}
    catch{add(counts,'unsupportedStepParts');continue;}
    const all=streams(bytes), code=index.version, tally=byCode[code]??={};
    for(const stream of index.streams){
      const candidates=sources.get(d+':'+stream.id);
      if(!candidates)continue;
      const b=Buffer.from(all[stream.name]);
      for(const [start,scalar] of candidates){
        const m=compare(b,scalar,code,model);
        if(!m)continue;
        for(const stat of [counts,tally]){
          add(stat,'pairedScalars');
          add(stat,'equalRadiusCircularEdge',Number(m.matching>0));
          add(stat,'equalRadiusCylinder',Number(m.cylinders>0));
          add(stat,'exactCopies',Number(m.duplicate));
          add(stat,'circleCentres',Number(m.isCentre));
          add(stat,'cylinderAxisOnly',Number(m.axisOnly));
          add(stat,'noVerifiedGeometry',Number(!m.isCentre&&!m.axisOnly));
          if(!m.isCentre)continue;
          add(stat,'toleranceBranch',Number(m.tolerance));
          add(stat,'circleCentresOfOtherRadius',Number(m.otherRadius));
          add(stat,'centresWithSeveralCircleAxes',Number(m.orientations>1));
          add(stat,'shiftedPointMatches',m.shifted);
          stat.maxCentreErrorMetres=Math.max(stat.maxCentreErrorMetres??0,m.miss);
        }
        if(m.isCentre)centreParts.add(d);
        if(m.axisOnly)axisParts.add(d);
        records.push([d,stream.id,code,start,scalar,m]);
      }
    }
  }
}
counts.distinctPartsWithCentre=centreParts.size;
counts.distinctPartsWithAxisOnly=axisParts.size;
records.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,byCode,records},null,2));
