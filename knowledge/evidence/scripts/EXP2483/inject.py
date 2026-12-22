from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
def edit(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
edit("Config-[01]-(?:ModelHeader|Partition|FeatureBodies\\/LocalBodies)", "Config-[01](?:-(?:ModelHeader|Partition|FeatureBodies\\/LocalBodies|ResolvedFeatures))?")
edit(" const a=A.read(f[0]);return", """
 let a;
 if(/^Config-[01](?:-ResolvedFeatures)?$/i.test(n)){
  const M=require(R+'/src/container/modern');
  assert(!M.isOLE2(src));
  const D=M.readDirectory(src),i=A.names.indexOf(f[0]),e=D[i];
  assert(e&&e.name===f[0]);
  const x=z.inflateRawSync(src.subarray(e.dataStart,e.dataStart+e.compSize),{info:true,maxOutputLength:e.size});
  assert(x.engine.bytesWritten===e.compSize&&x.buffer.length===e.size&&M.crc32(x.buffer)===e.crc);
  a=x.buffer;
 }else a=A.read(f[0]);
 return""")
edit("const rawArchive=[];", """
const extra=[],scoped=[];
const rawArchive=[];
""")
edit(" const stores=BODYs.map(B=>{","""
 const faceNames=new Map();
 for(const a of g.nodes){
  if(a.type!==81)continue;
  const f=N.get(ptr(a,'owner')),d=N.get(ptr(a,'definition')),i=d?.type===80?N.get(ptr(d,'identifier')):null;
  if(f?.type!==14||i?.type!==79||i.values.string!=='FACE_ID_2001')continue;
  const r=ss.get(a.index+':ATTRIBUTE.fields');
  assert(r.kind==='p'&&r.start>=a.start&&r.end<=a.end&&Array.isArray(a.values.fields));
  const w=[]; let at=r.start;
  for(const k of a.values.fields){
   const lo=g.header.littleEndian?b.readInt16LE(at):b.readInt16BE(at);
   assert(lo!==0);
   const hi=lo<0?(g.header.littleEndian?b.readInt16LE(at+2):b.readInt16BE(at+2)):0;
   assert(lo>0||hi>0);assert.equal(lo>0?lo-1:hi*32767-lo-1,k);
   at+=lo>0?2:4;
   const n=N.get(k);if(n?.type!==82)continue;
   const p=ss.get(n.index+':INT_VALUES.values');
   assert(p.kind==='d'&&p.end-p.start===4*n.values.values.length);
   for(let j=0;j<n.values.values.length;j++){
    const x=g.header.littleEndian?b.readInt32LE(p.start+4*j):b.readInt32BE(p.start+4*j);
    assert.equal(x,n.values.values[j]);w.push(x);
   }
  }
  assert.equal(at,r.end);assert(w.length>=5);
  const v=faceNames.get(f.index)??[];v.push([w[1],w[2]>>>0]);faceNames.set(f.index,v);
 }
 const stores=BODYs.map(B=>{""")
edit("  const types={};for(const i of faceIds){","""
  assert(complete);
  extra.push([sha(b),B.index,faceIds.map(id=>{
   const f=N.get(id),p=ss.get(id+':FACE.node_id');
   assert(p.kind==='d'&&p.end-p.start===4&&p.start>=f.start&&p.end<=f.end);
   const nodeId=g.header.littleEndian?b.readInt32LE(p.start):b.readInt32BE(p.start);
   assert.equal(nodeId,f.values.node_id);
   return [id,nodeId,faceNames.get(id)??[]];
  })]);
  const types={};for(const i of faceIds){""")
edit(" assert(l);","""
 assert(l);
 const config=exact('Config-'+id),rf=exact('Config-'+id+'-ResolvedFeatures');
 scoped.push([id,...[config,rf].map(v=>v?[v.index,v.bytes,v.digest,v.data.toString('base64')]:null)]);
""")
edit('console.log(JSON.stringify(out));','console.log(JSON.stringify({original:out,extra,scoped}));')
print(s,end='')
