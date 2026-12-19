'use strict';

const fs=require('node:fs'), path=require('node:path'), z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,reader,scripts,source]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'), XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const {topology}=require(reader+'/src/parasolid/topology');
const codecs={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const jobs=new Map(), output=[];
for (const row of JSON.parse(fs.readFileSync(source)).rows) {
 if (!row.sameConfig) continue;
 if (!jobs.has(row.file)) jobs.set(row.file,[]);
 jobs.get(row.file).push(row);
}

function index(nodes) {
 const byId=new Map(nodes.map(n=>[n.index,n])), out=new Map();
 for (const n of nodes) {
  if (n.type!==81 || byId.get(byId.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001') continue;
  const face=byId.get(n.values.owner), v=byId.get(n.values.fields[2])?.values?.values;
  if (face?.type!==14||v?.length!==5) continue;
  const shell=byId.get(face.values.shell||face.values.front_shell);
  const body=byId.get(shell?.values.body), region=byId.get(shell?.values.region);
  if (body?.type!==12||region?.type!==19||region.values.body!==body.index) continue;
  const pair=v[1]+':'+(v[2]>>>0);
  if (!out.has(pair)) out.set(pair,[]);
  out.get(pair).push([v[4],body.index,face.values.node_id??face.index,face.index,v[0]]);
 }
 return out;
}

function stage(q,ns,name) {
 const labels=index(ns);
 for (const row of q) {
  row.states++;
  const matched=labels.get(row.pair.join(':'))??[];
  if (!matched.length) continue;
  row.comparable++;
  for (const [i,word] of row.words.entries()) {
   const hits=matched.filter(x=>x[0]===word);
   if (!hits.length) continue;
   row.hit[i].add(name);
   for (const v of hits) row.owners[i].add(v.slice(1).join(':'));
  }
 }
}

function init(r) {
 return {...r,states:0,comparable:0,hit:r.words.map(()=>new Set()),owners:r.words.map(()=>new Set())};
}

function merge(x,y) {
 x.states+=y.states;
 x.comparable+=y.comparable;
 for (let j=0;j<x.hit.length;j++) {
  for (const v of y.hit[j]) x.hit[j].add(v);
  for (const v of y.owners[j]) x.owners[j].add(v);
 }
}

for (const f of fs.readdirSync(root,{recursive:true}).toSorted()) {
 if (!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part')) continue;
 const raw=fs.readFileSync(path.join(root,f)), sha=createHash('sha256').update(raw).digest('hex');
 const requested=jobs.get(sha);
 if (!requested) continue;
 jobs.delete(sha);
 const work=requested.map(init), all=P.streams(raw,codecs);
 let validDelta=0, rejectedDelta=0, base=0;
 for (const [n,data] of Object.entries(all)) {
  const id=n.match(/(?:^|\/)Config-(\d+)-Partition$/i);
  if (!id) continue;
  const config=Number(id[1]), want=work.filter(x=>x.config===config);
  if (!want.length) continue;
  const parts=P.sections(data,0,codecs).out;
  for (const [i,p] of parts.entries()) {
   if (p.kind!=='partition') continue;
   const b=Buffer.from(p.body), parsed=XT.parse(b,true);
   if (parsed.error||topology(parsed).errors.length) continue;
   stage(want,parsed.nodes,i+':base');
   base++;
   if (parts[i+1]?.kind!=='deltas') continue;
   const trial=want.map(init);
   const result=delta(Buffer.from(parts[i+1].body),{bytes:b,parsed},XT,
     (group,live)=>stage(trial,[...live.values()],i+':'+group.id));
   if (result.error||Object.keys(result.mismatch??{}).length) {
    rejectedDelta++;
    continue;
   }
   validDelta++;
   for (const [j,r] of want.entries()) merge(r,trial[j]);
  }
 }
 for (const r of work) {
  output.push({file:sha,code:r.code,stream:r.stream,expanded:r.expanded,at:r.at,
    config:r.config,group:r.group,states:r.states,comparable:r.comparable,
    nativeBases:base,validDelta,rejectedDelta,
    hits:r.hit.map(x=>x.size),owners:r.owners.map(x=>x.size)});
 }
}
if (jobs.size) throw Error('Fixture hash missing');
console.log(JSON.stringify(output.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)));
