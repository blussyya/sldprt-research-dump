'use strict';

const fs=require('node:fs'), zlib=require('node:zlib'), path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const dir=process.argv[2];
const a={
  files:0, inputBytes:0, physical:{}, nonzero:{}, versions:{}, streams:0, streamBytes:0,
  streamRanges:{}, families:{}, configurations:{}, display:{}, schemas:{}, payloads:{},
  payloadRanges:{}, chunkCounts:{}, plainRefs:{}, baseNodes:{}, deltaNodes:{},
  stages:{}, pointerTags:{}, wideVectors:0, excess:{}, extraTypes:[], forks:[], index3:[],
  auxiliary:[], historyTails:{}, noFaces:[]
};
function add(o,k,n=1) {o[k]=(o[k]||0)+n;}
function merge(o,m) {for (const [k,n] of Object.entries(m||{})) add(o,k,n);}
function row(o,k) {return o[k]??={};}
function display(x) {
  if (x) {
    add(a.display,'streams');
    add(a.display,'withFaces',Number(x.faces>0));
    merge(a.display,x);
  }
}
const fingerprint=createHash('sha256');
for (const file of fs.readdirSync(dir).filter(f=>f.endsWith('.json.gz')).sort()) {
  const data=zlib.gunzipSync(fs.readFileSync(path.join(dir,file)));
  const f=JSON.parse(data);
  assert.equal(file,f.sha+'.json.gz');
  fingerprint.update(data);
  a.files++;
  a.inputBytes+=f.size;
  merge(a.physical,f.totals);
  merge(a.nonzero,f.nonzero);
  const v=row(a.versions,f.version);
  add(v,f.container);
  add(v,'bytes',f.size);
  const id=f.sha.slice(0,8);
  add(a.configurations,f.streams.filter(s=>s.type==='Config-N-Partition').length);
  const faces=f.streams.find(s=>s.type.startsWith('DisplayLists'));
  if (!faces || !(faces.display||faces.parts[0].display).faces) {
    const count=type=>f.streams.filter(s=>s.type===type).flatMap(s=>s.parts)
      .filter(p=>p.kind!=='deltas').reduce((n,p)=>n+(p.rec[14]?.count||0),0);
    a.noFaces.push([id,!!faces,count('Config-N-Partition'),count('LocalBodies')]);
  }
  for (const s of f.streams) {
    a.streams++;
    a.streamBytes+=s.n;
    if (s.type==='History') add(a.historyTails,s.tail||'absent');
    const g=row(a.families,s.type);
    add(g,'count');
    add(g,'bytes',s.n);
    add(g,'outside',s.totals.outside||0);
    merge(a.streamRanges,s.totals);
    display(s.display);
    for (const p of s.parts) {
      assert(!p.error);
      if (p.chunks) add(a.chunkCounts,p.chunks.length);
      if (p.schema) add(a.schemas,p.schema);
      const t=row(a.payloads,p.kind);
      add(t,'count');
      add(t,'bytes',p.n);
      add(t,'mapped',p.covered);
      display(p.display);
      merge(row(a.payloadRanges,p.kind),p.fields||p.totals);
      if (p.kind==='deltas') {
        assert.equal(Object.keys(p.mismatch).length,0);
        assert.equal(p.visited,p.stages.length);
        merge(a.deltaNodes,p.rec);
        merge(a.pointerTags,p.tags);
        a.wideVectors+=p.wide||0;
        if (p.extraTypes) a.extraTypes.push([id,s.name,p.extraTypes]);
        if (p.stages.some(x=>x.header[4])) {
          a.forks.push([id,p.stages.filter(x=>x.header[4]||x.extra[0])]);
        }
        for (const x of p.stages) {
          if (x.startsWithFour) a.index3.push([id,x.id,x.removalOffset]);
          if (!x.to) {add(a.stages,'terminal'); continue;}
          add(a.stages,x.header[4]?'side':'main');
          for (const k of ['ins','del','repl']) add(a.stages,k,x[k]);
          add(a.excess,x.word-x.repl);
        }
      } else if (p.schema) {
        merge(a.plainRefs,p.refs);
        for (const [k,r] of Object.entries(p.rec)) merge(row(a.baseNodes,k),r);
        if (['Config-N','CnfgObjs','Config-N-StockBodies'].includes(s.type)) {
          a.auxiliary.push([id,s.name,p.start,p.end,p.n,p.rec[14]?.count||0]);
        }
      }
    }
  }
}
assert.equal(a.files,217);
a.mapsSha256=fingerprint.digest('hex');
console.log(JSON.stringify(a,null,2));
