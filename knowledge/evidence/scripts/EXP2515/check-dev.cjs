'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e';
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const load=p=>JSON.parse(fs.readFileSync(p)),xz=p=>JSON.parse(execFileSync('xz',['-dc',p],{maxBuffer:64<<20}));
const selected=load(S+'/EXP2082/inventory.json').solids.filter(x=>x.family.startsWith('circular plate with'));
assert.equal(selected.length,4);
const negative=load(S+'/EXP1970/proof.json').find(r=>r.h.startsWith('495c9dda'));
assert(negative&&negative.body===2&&negative.nativeMember===1);
selected.push({fileSHA256:negative.h,corpus:'net',saveCode:negative.code,config:negative.config,faceCount:negative.faces.length});
const C=new Map(xz(S+'/EXP1448/checked.json.xz').rows.map(x=>[x.h,x]));
const prior=new Map(['original','net'].flatMap(g=>xz(S+'/EXP2271/'+g+'.json.xz')).map(x=>[x.h,x]));
const CV=path.resolve(process.argv[2]);
assert.equal(execFileSync('git',['-C',CV,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),'29b54fff23a80b33164b46e35e5e264756f226fb');
function source(p,sha){
 const b=fs.readFileSync(CV+'/'+p),h=createHash('sha1').update(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b])).digest('hex');
 assert.equal(h,sha);return b.toString('utf8');
}
const t={exports:{}};
new Function('module','exports',source('src/parasolid/topology.js','d9910fab529635ef9a37dd044e717bdcd5fc7735'))(t,t.exports);
const a={exports:{}};
new Function('module','exports','require',source('src/brep/analytic-solid.js','879381425a30400e4de3850db7d6510a67f4c19c'))(a,a.exports,k=>{assert.equal(k,'../parasolid/topology');return t.exports;});
const sha=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},inflateRaw:z.inflateRawSync};
const wanted=new Map(selected.map(x=>[x.fileSHA256,x])),rows=[];
for(const group of ['original','net']){
 const root=W+(group==='original'?'/research':'/net-source/parts');
 for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),q=wanted.get(h);if(!q)continue;wanted.delete(h);
  const p0=prior.get(h),cp=C.get(h),A=L.archive(raw);
  assert(q.corpus===group&&A.code===q.saveCode&&cp.group===group);
  const src=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
  const m=JSON.parse(execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
  const sel=L.select(A,m);assert.deepEqual(sel,cp.sel);assert.equal(sel.selected,q.config);
  const cn=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+q.config+'-Partition$','i').test(n));assert.equal(cn.length,1);
  const names=A.names;
  const sb=A.read(cn[0]);assert.equal(sha(sb),p0.streamDigest);
  const s=P.sections(sb,0,codec);assert(!s.error&&s.out[0]?.kind==='partition');
  const x=Buffer.from(s.out[0].body),g=X.parse(x,true);assert.equal(sha(x),p0.digest);
  assert(!g.error&&g.terminated&&g.consumed===g.total);
  const bodies=L.bodies(g);
  const geom=g.nodes.filter(n=>['PLANE','CYLINDER','CIRCLE'].includes(n.name));
  const precision=g.nodes.filter(n=>['FACE','EDGE','VERTEX'].includes(n.name)).map(n=>n.values.tolerance);
  const cardinal=geom.every(n=>{const v=n.values,axis=v.normal??v.axis;return axis&&axis.filter(x=>Math.abs(x)===1).length===1&&axis.every(x=>x===0||Math.abs(x)===1)});
  let exactDev;
  try{exactDev=a.exports.verifyAnalyticSolid(g);}catch(e){exactDev=e.message}
  rows.push({h,group,c:A.code,faces:q.faceCount,bodies,unresolved:g.unresolved.length,precision:[precision.length,precision.filter(v=>v===null).length],cardinal,geomCount:geom.length,
   local:names.filter(n=>/LocalBodies$/i.test(n)).length,body:names.filter(n=>/Config-\d+-Body$/i.test(n)).length,exactDev});
 }
}
assert.equal(wanted.size,0);console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
