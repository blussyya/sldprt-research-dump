'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,CHECK]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};

function inspect(xt,g,t,proof){
 const N=new Map(g.nodes.map(n=>[n.index,n])), S=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{const s=slot(n,k);assert(s&&s.kind!==null);return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];};
 const val=(n,k)=>{const s=slot(n,k);assert(s&&s.value===n.values[k]);return s.value;};
 const ptr=(n,k)=>{
    const s=slot(n,k);assert(s&&s.kind==='p'&&s.value===n.values[k]);const r=xt.readInt16BE(s.start);
    const v=r>0?r-1:xt.readInt16BE(s.start+2)*32767-r-1;
    assert(r!==0&&v===s.value);return N.get(v);
 };
 const supportRows=[];
 for(const e of g.nodes.filter(x=>x.type===38)){
  const pair=e.values.surface.map(i=>N.get(i));
  if(pair.length!==2||pair.some(q=>!q))continue;
  if(!pair.some(n=>n.type===67))continue;
  const c=ptr(e,'chart'),a=ptr(e,'intersection_data');
  if(c?.type!==40||a?.name!=='INTERSECTION_DATA'||a.values.uv_type!==4)continue;
  assert(g.nodes.filter(n=>n.type===38&&n.values.chart===c.index).length===1);
  assert(g.nodes.filter(n=>n.type===38&&n.values.intersection_data===a.index).length===1);
  const path=pair.findIndex(q=>q.type===67), sw=pair[path],P=pair[1-path],section=ptr(sw,'section');
  const ownerCoords=raw(sw,'sweep'),scale=raw(sw,'scale');
  const rows=c.values.chart_count; const bits=raw(a,'values'),xyz=raw(c,'hvec');
  if(bits[1]-bits[0]!==rows*32||xyz[1]-xyz[0]!==rows*24)continue;
  const ds=section?.type===134?ptr(section,'nurbs'):null;
  let B=null;
  if(ds?.type===136){
    const names=['degree','n_vertices','vertex_dim','n_knots','periodic','closed','rational'];
    const p=ptr(ds,'bspline_vertices'), k=ptr(ds,'knots'), m=ptr(ds,'knot_mult');
    assert(p?.type===45&&k?.type===128&&m?.type===127);
    B={n:ds.index, ...Object.fromEntries(names.map(k=>[k,val(ds,k)])),
       cs:raw(p,'vertices'),ks:raw(k,'knots'),ms:m.values.mult,sense:section.values.sense};
  }
  const terminal=(k)=>{const q=ptr(e,k);return q?{id:q.index,kind:q.name,p:slot(q,'hvec')?raw(q,'hvec'):null,flag:q.values.type}:null;};
  const owner=ptr(e,'owner'), edge=owner?.name==='EDGE'&&owner.values.curve===e.index?owner:null;
  const body=edge?ptr(edge,'owner'):null;
  if(edge)assert(body?.name==='BODY'&&body.values.body_type===1);
  const f=edge?ptr(edge,'fin'):null, mate=f?.name==='FIN'?ptr(f,'other'):null;
  const point=f=>{
     const v=N.get(f?.values.vertex),p=N.get(v?.values.point);
     if(v?.name!=='VERTEX'||p?.name!=='POINT'||p.values.owner!==v.index)return null;
     const loop=N.get(f.values.loop), face=N.get(loop?.values.face), carrier=N.get(face?.values.surface);
     assert(loop?.name==='LOOP'&&face?.name==='FACE'&&['SWEPT_SURF','CYLINDER'].includes(carrier?.name));
     assert(v.values.owner===body.index);
     const shell=N.get(face.values.shell),region=N.get(shell?.values.region);
     assert(shell?.name==='SHELL'&&region?.name==='REGION'&&region.values.body===body.index);
     return {id:p.index,fin:f.index,sense:f.values.sense,face:face?.index,surface:face?.values.surface,rawSurfaceOwner:carrier.values.owner,
             curve:f.values.curve,point:raw(p,'pvec')};
  };
  const actualEnds=f?.name==='FIN'&&mate?.name==='FIN'&&f.values.edge===edge.index&&mate.values.edge===edge.index
    &&mate.values.other===f.index&&f.values.sense!==mate.values.sense?[point(f),point(mate)]:null;
  supportRows.push({edge:e.index,owner:owner?.index,ownerType:owner?.name,body:body?.index,actualEnds,path,sw:sw.index,peerId:P.index,section:section?.index,kind:section?.name,
                    line:section?.type===30?{p:raw(section,'pvec'),d:raw(section,'direction')}:null,
                    B,axis:ownerCoords,scale,peer:P.name,p:P.type===50?raw(P,'pvec'):null,n:P.type===50?raw(P,'normal'):null,cyl:P.name==='CYLINDER'?{p:raw(P,'pvec'),n:raw(P,'axis'),r:raw(P,'radius')}:null,uvw:bits,xyz,rows,
                    chart:c.index,companion:a.index,limits:[terminal('start'),terminal('end')]});
 }
 return {supportRows};
}

const rows=[],totals={};
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.filter(q=>q.group==='net'&&q.h.startsWith('ce779048')).map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined){bump(totals,'unselected');continue;}
 const A=L.archive(raw);
 assert.equal(A.code,q.code);
 const pick=n=>{const k=A.exact(n);return k?A.read(k).toString('base64'):null;};
 const parsed=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
     input:JSON.stringify({[h]:{code:A.code,cmgr:pick('CMgr'),header:pick('CMgrHdr2')}})
 }))[h];
 assert.deepEqual(L.select(A,parsed),q.sel);
 const name=A.names.find(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
 });
 if(!name){bump(totals,'missingPartition');continue;}
 const stream=A.read(name),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){
   bump(totals,'unsupportedPartition');continue;
 }
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    bump(totals,'unsupportedTransmit');continue;
 }
 bump(totals,'complete');

 const b=inspect(bytes,g);
 const roster=L.bodies(g);
 for(const row of b.supportRows){
    const [owner]=roster.filter(x=>x.ptr===row.body&&x.type==='solid'&&x.member===1);
    assert(owner, 'no selected solid body membership');
 }
 rows.push({h,code:q.code,config:cfg,stream:A.names.indexOf(name),frame:0,
            streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,...b});
}
assert(!wanted.size&&rows.length===1);
console.log(JSON.stringify(rows));
