from pathlib import Path
import json,lzma,subprocess,hashlib,sys
W=Path(sys.argv[1]).resolve();S=W/'research/knowledge/evidence/scripts'
P=[r for r in json.load(lzma.open(S/'EXP2048/census.json.xz'))['rows']if r['h'].startswith(('346a04bc','766ad273'))]
Q=[r for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']if r['h'] in {p['h']for p in P}]
src=r'''
const fs=require('fs'),path=require('path'),assert=require('assert/strict'),z=require('zlib'),H=require('crypto');
const [W,S]=process.argv.slice(1),R=W+'/reader-7fc7a2e';
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs'),hash=b=>H.createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const pin=JSON.parse(fs.readFileSync(0,'utf8')),out=[],extra=[];
const memberPin=new Map(JSON.parse(require('child_process').execFileSync('xz',['-dc',S+'/EXP2464/proof.json.xz'],{maxBuffer:64*1024*1024})).frames.map(r=>[r.h+':'+r.i+':'+r.j,r]));
for(const file of fs.readdirSync(W+'/research',{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(W+'/research',file)),h=hash(raw),old=pin.P.find(x=>x.h===h);if(!old)continue;
 const A=L.archive(raw),q=pin.Q.find(x=>x.h===h),src=k=>{const x=A.exact(k);return x?A.read(x).toString('base64'):null};
 const cmgr=JSON.parse(require('child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
 assert.deepEqual(L.select(A,cmgr),q.sel);assert.equal(A.code,17000);assert.equal(q.sel.selected,0);
 const ps=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n)),ls=A.names.filter(n=>/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n));
 assert(ps.length===1&&ls.length===1&&old.local.length===1);const sb=A.read(ps[0]),p=P.sections(sb,0,codec);assert(!p.error&&hash(sb)===old.primaryDigest);
 const base=p.out.filter(k=>k.kind==='partition');assert(base.length===1);const x=Buffer.from(base[0].body),g=X.parse(x,true);assert(!g.error&&g.terminated&&g.total===g.consumed&&hash(x)===old.sources[0].digest&&!L.bodies(g).length&&g.nodes.length===1);
 const W0=g.nodes[0];assert(W0.name==='WORLD'&&W0.index===1&&W0.values.body===0&&!g.header.littleEndian);
 const wspan=g.spans.find(s=>s.node===W0.index&&s.label==='WORLD.body');assert(wspan?.kind==='p'&&wspan.end-wspan.start===2&&x.readInt16BE(wspan.start)===1);
 assert.deepEqual([wspan.start,wspan.end],old.sources[0].worldBodyNullSpan);
 assert(p.out.length===2&&p.out[0].kind==='partition'&&p.out[1].kind==='deltas');
 const dp=p.out.filter(k=>k.kind==='deltas');assert(dp.length===1);const dz=Buffer.from(dp[0].body),prior=old.states[0],hist=[],historyTypes=[];assert(hash(dz)===prior.digest&&prior.guarded);
 const dr=delta(dz,{bytes:x,parsed:g},X,(step,live)=>{const types=[...live.values()].map(n=>n.name);assert.deepEqual(types,['WORLD']);historyTypes.push(types);hist.push(step.id)});assert(!dr.error&&dr.covered===dz.length&&!Object.keys(dr.mismatch??{}).length);assert.deepEqual(hist,prior.steps.map(k=>k.id));assert.deepEqual(hist,[3,4]);
 const lb=A.read(ls[0]),a=old.local[0];assert(hash(lb)===old.localDigest&&a.end===lb.length&&a.at+4+lb.readUInt32LE(a.at)===a.end);
 const loc=P.sections(lb.subarray(0,a.end),a.at,codec);assert(!loc.error&&loc.out.length===1&&loc.out[0].kind==='plain');const y=Buffer.from(loc.out[0].body),ng=X.parse(y,true);
 assert(!ng.error&&ng.total===ng.consumed&&ng.terminated&&hash(y)===a.digest&&ng.nodes.length===134&&ng.header.schema===g.header.schema);
 const [b,...more]=L.bodies(ng);assert(!more.length&&b?.member===1&&b.type==='solid'&&b.ptr===1&&b.faces===4&&b.atom===106&&b.modifier===73&&!ng.header.littleEndian);
 const mp=memberPin.get(h+':0:0');assert(mp?.owner===b.ptr&&mp.cfg===0&&mp.streamDigest===hash(lb)&&mp.expandedDigest===hash(y)&&mp.member===1&&mp.header?.flag===0);
 assert.deepEqual(mp.frame,[a.at,a.end]);assert(lb.readUInt32LE(0)===1&&lb.readUInt32LE(mp.header.wordAt)===0&&mp.memberSpan[1]-mp.memberSpan[0]===4&&y.readInt32BE(mp.memberSpan[0])===1);
 const ids=new Set(ng.nodes.map(n=>n.index)),unresolved=[];
 for(const n of ng.nodes)for(const s of ng.spans.filter(s=>s.node===n.index&&s.kind==='p')){
   const k=s.label.slice(n.name.length+1),v=n.values[k];if(!Number.isInteger(v)||v===0||ids.has(v))continue;
   const r=y.readInt16BE(s.start),i=r>0?r-1:y.readInt16BE(s.start+2)*32767-r-1;assert(v===i&&s.end-s.start===(r>0?2:4));
   unresolved.push({node:n.index,type:n.name,field:k,target:v,span:[s.start,s.end]});
 }
 const bodyNode=ng.nodes.find(n=>n.index===b.ptr&&n.name==='BODY');assert(bodyNode);
 const bodyRootSlots={};
 for(const k of ['owner','child','ref_instance','surface','curve','point','next','previous']){
    const s=ng.spans.find(z=>z.node===b.ptr&&z.label==='BODY.'+k);
    if(!s||s.start===s.end){bodyRootSlots[k]={state:'not transmitted'};continue;}
    const a=y.readInt16BE(s.start),i=a>0?a-1:y.readInt16BE(s.start+2)*32767-a-1;
    assert(a!==0&&s.kind==='p'&&s.end-s.start===(a>0?2:4)&&i===bodyNode.values[k]);
    bodyRootSlots[k]={state:i===0?'literal null':'nonzero pointer',target:i,span:[s.start,s.end]};
    if(['next','previous'].includes(k)){assert(!i||!ids.has(i));}else assert(i===0);
 }
 const cfg='Config-0',localName=ls[0].replace(/^Contents\//,'');
 const competitors=A.names.map(n=>n.replace(/^Contents\//,'')).filter(k=>k!==localName&&(/(?:^|\/)LocalBodies$/i.test(k)&&(!/Config-\d+-FeatureBodies\//i.test(k)||k.toLowerCase().includes(cfg.toLowerCase()+'-featurebodies/'))||/(?:^|\/)Config-0-Body$/i.test(k)));
 assert(competitors.length===0);
 const nodeTypes={};for(const n of ng.nodes)nodeTypes[n.name]=(nodeTypes[n.name]??0)+1;
 const key=u=>u.node+':'+u.field+':'+u.target;
 assert.deepEqual(unresolved.map(key).sort(),ng.unresolved.map(u=>u.from+':'+u.field+':'+u.target).sort());
 assert(unresolved.length===15&&unresolved.filter(u=>u.type==='BODY'&&u.node===1&&u.field==='next'&&u.target===4).length===1&&unresolved.filter(u=>u.type==='ATTRIB_DEF'&&u.field==='next').length===14&&unresolved.every(u=>u.span[1]-u.span[0]===2));
 extra.push({h,canonicalWorld:{node:W0.index,body:null,bodySpan:[wspan.start,wspan.end]},historyTypes,localFrame:mp.frame,archiveDeclaredEntries:lb.readUInt32LE(0),memberSpan:mp.memberSpan,header:mp.header,body:b,
    ordinaryScopeIds:A.names.filter(n=>/^(?:Contents\/)?Config-\d+-Partition$/i.test(n)).map(n=>Number(n.match(/Config-(\d+)/i)[1])),
    localScopeIds:A.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n)).map(n=>Number(n.match(/Config-(\d+)/i)[1])),
    ghostDirectoryNames:A.names.filter(n=>/(?:^|\/)Config-\d+-GhostPartition$/i.test(n)).length,allParserUnresolvedAccounted:true,ordinarySectionKinds:p.out.map(r=>r.kind),schema:g.header.schema,archiveSchema:ng.header.schema,bodyRootSlots,competingNativeDirectoryCount:competitors.length,nodeTypes});
 out.push({h,selected:q.sel,primaryStream:hash(sb),primaryTransmit:hash(x),delta:hash(dz),history:hist,localStream:hash(lb),frame:hash(y),unresolved,directoryDisplayNames:A.names.filter(n=>/displaylists/i.test(n)).length,body:b.ptr});
}
assert(out.length===2);out.sort((a,b)=>a.h.localeCompare(b.h));extra.sort((a,b)=>a.h.localeCompare(b.h));
const baseline=hash(Buffer.from(JSON.stringify(out)+'\n'));assert.equal(baseline,'810af7d9b0927a9a38687c6b2c4c6e8c780ea74d663cdba8562570f2df96c6eb');
console.log(JSON.stringify({baselineDigest:baseline,rows:out,supplement:extra}));
'''
r=subprocess.run(['node','-e',src,'--',str(W),str(S)],input=json.dumps(dict(P=P,Q=Q)).encode(),capture_output=True,timeout=180)
if r.returncode: print(r.stderr.decode()[-2000:]);raise SystemExit(r.returncode)
print(json.dumps(json.loads(r.stdout),sort_keys=True,separators=(',',':')))
