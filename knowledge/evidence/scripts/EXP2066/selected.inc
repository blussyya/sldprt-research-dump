const [q]=JSON.parse(fs.readFileSync(MAN)).rows;
const h=q.h,raw=fs.readFileSync(path.join(FIX,fs.readdirSync(FIX,{recursive:true}).find(x=>path.basename(x).startsWith('9cc04b03')&&/.sldprt$/i.test(x))));
assert(hash(raw)===h&&q.group==='original'&&q.code===15000&&q.sel.selected===0);
const inventory=JSON.parse(fs.readFileSync(S+'/EXP2026/inventory.json'));
assert(![...inventory.solids,...inventory.sheets].some(r=>r.fileSHA256===h));
const A=L.archive(raw);
function meta(k){const n=A.exact(k);return n?A.read(n).toString('base64'):null;}
const {execFileSync}=require('node:child_process');
const metadata=JSON.parse(execFileSync('python3',['-B',path.join(S,'EXP1284/check_cmgr_rows.py'),S],
 {input:JSON.stringify({[h]:{code:A.code,cmgr:meta('CMgr'),header:meta('CMgrHdr2')}})}))[h];
const cfg=L.select(A,metadata);
assert.deepEqual(cfg,q.sel);
const names=A.names.filter(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
assert(names.length===1&&!A.names.some(n=>/Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
const x=A.read(names[0]),p=P.sections(x,0,codec);
assert(!p.error&&p.out[0].kind==='partition');
const bytes=Buffer.from(p.out[0].body),g=X.parse(bytes,true),N=new Map(g.nodes.map(n=>[n.index,n]));
assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
const [body]=L.bodies(g),M=B.build(g),[F,E,V]=maps(g,N);
assert(L.bodies(g).length===1&&body.type==='solid'&&body.member===1&&!body.ambiguousMember&&M.faces.length===93);
const top=topology(g,body,N);
console.log(JSON.stringify({h,config:0,code:A.code,body:body.ptr,cfg,stream:hash(x),expanded:hash(bytes),
  top,profile:checkProfiles(bytes,g,N,body,q,E)}));
