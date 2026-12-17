'use strict';

const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const zlib=require('node:zlib');
const child=require('node:child_process');
const [root,maps,reader,source]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const X=require(path.join(reader,'src/parasolid/xt'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const raw=JSON.parse(child.execFileSync('xz',['-dc',source],{maxBuffer:64*1024*1024}));
const wanted=new Map();
for(const r of raw){
  if(!r[6])continue;
  if(!wanted.has(r[0]))wanted.set(r[0],[]);
  wanted.get(r[0]).push(r);
}
const byCode={},rows=[];
const inc=(o,k,n=1)=>o[k]=(o[k]||0)+n;

const files=fs.readdirSync(root,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).sort();
for(const rel of files){
  const b=fs.readFileSync(path.join(root,rel)),d=hash(b);
  if(!wanted.has(d))continue;
  const work=wanted.get(d);
  wanted.delete(d);
  const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,d+'.json.gz'))));
  const g=byCode[map.version]??(byCode[map.version]={});
  const all=P.streams(b),ids=new Map(),errors=new Set();
  for(const [k,data] of Object.entries(all)){
    const m=/(?:^|\/)Config-(\d+)-GhostPartition$/.exec(k);
    if(!m)continue;
    const cfg=Number(m[1]),set=new Set();
    ids.set(cfg,set);
    inc(g,'ghostPartitions');
    let sections;
    try{sections=P.sections(data,0);}catch(e){errors.add(cfg);continue;}
    if(sections.error)errors.add(cfg);
    for(const s of sections.out){
      let parsed;
      try{parsed=X.parse(s.body,true);}catch(e){errors.add(cfg);continue;}
      if(parsed.error){errors.add(cfg);continue;}
      inc(g,'ghostSectionsParsed');
      const nodes=new Map(parsed.nodes.map(n=>[n.index,n]));
      for(const at of parsed.nodes.filter(n=>n.name==='ATTRIBUTE')){
        const dt=nodes.get(at.values.definition);
        const name=nodes.get(dt?.values.identifier)?.values.string;
        if(name!=='GHOST_REF_BODY_ID_2001'||nodes.get(at.values.owner)?.name!=='BODY')continue;
        const fields=at.values.fields??[];
        const val=fields.map(i=>nodes.get(i)?.values).find(v=>v?.values)?.values?.[0];
        if(!Number.isInteger(val))continue;
        set.add(val);
        inc(g,'ghostBodyAttributes');
      }
    }
  }

  for(const [,i,c,a,z,route,gid] of work){
    const nm=map.streams.find(s=>s.id===i).name;
    const m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/.exec(nm);
    if(!m)throw Error('Missing configuration number');
    const cfg=Number(m[1]),set=ids.get(cfg);
    const other=[...ids].some(([k,v])=>k!==cfg&&v.has(gid));
    inc(g,'positiveCandidates');
    let found=null,higher=null;
    if(!set)inc(g,'withoutPairedGhostPartition');
    else if(!set.size)inc(g,'withoutReadableBodyAttributes');
    else{
      inc(g,'compared');
      found=set.has(gid);
      higher=set.has(gid+1);
      inc(g,'sameConfigExact',Number(found));
      inc(g,'sameConfigOneHigher',Number(higher));
      inc(g,'anotherConfigExact',Number(other));
      inc(g,'onlyOtherConfigExact',Number(other&&!found));
      inc(g,'uniqueToSameConfig',Number(found&&!other));
    }
    if(errors.has(cfg))inc(g,'sameConfigHasParseError');
    rows.push([d.slice(0,8),i,c,a,z,cfg,route,set?.size??null,found,higher,other,errors.has(cfg)]);
  }
}
if(wanted.size)throw Error('Missing fixtures: '+wanted.size);
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({byCode,rows},null,2));
