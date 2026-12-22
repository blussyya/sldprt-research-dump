from pathlib import Path
import json,lzma,sys
S,T=map(Path,sys.argv[1:])
q=json.load(lzma.open(S/'EXP1448/checked.json.xz'))
r=[x for x in q['rows'] if x['h'].startswith(('34fe5ff1','a4ecc6f5'))]
assert len(r)==2
(T/'scope').write_text(json.dumps(dict(rows=r)))
src=(S/'EXP2048/replay-archive.cjs').read_text()
p='function parseLocal(data){'
extra="""function faceNames(bytes,g){
 const M=new Map(g.nodes.map(n=>[n.index,n])),out=[];
 for(const a of g.nodes){
  if(a.type!==81)continue;
  const f=M.get(a.values.owner),d=M.get(a.values.definition),i=M.get(d?.values.identifier);
  if(f?.type!==14||d?.type!==80||i?.type!==79||i.values.string!=='FACE_ID_2001')continue;
  const b=M.get(M.get(f.values.shell)?.values.body||M.get(f.values.front_shell)?.values.body);
  const v=M.get(a.values.fields?.[2]);
  if(b?.type!==12||v?.type!==82||!Array.isArray(v.values.values)||v.values.values.length<5)continue;
  const slot=g.spans.find(s=>s.node===v.index&&s.label==='INT_VALUES.values'),w=v.values.values;
  assert(slot&&slot.end-slot.start===4*w.length);
  assert(w.every((x,j)=>x===(g.header.littleEndian?bytes.readInt32LE(slot.start+4*j):bytes.readInt32BE(slot.start+4*j))));
  out.push([b.index,f.index,f.values.node_id,w[1],w[2]>>>0]);
 }
 return out;
}
"""
assert src.count(p)==1
src=src.replace(p,extra+p).replace('refusal:!g,scope:', 'refusal:!g,names:g?faceNames(bytes,g):null,scope:')
src=src.replace('const raw=pp.length?',"""const rf=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(n));assert.equal(rf.length,1);
 const rawFile=fs.readFileSync(full),M=require(R+'/src/container/modern'),dir=M.readDirectory(rawFile);
 const rfIndex=dir.findIndex(e=>e.name===rf[0]),e=dir[rfIndex];assert(e&&/ResolvedFeatures$/i.test(e.name));
 const rfBytes=z.inflateRawSync(rawFile.subarray(e.dataStart,e.dataStart+e.compSize));assert.equal(rfBytes.length,e.size);assert.equal(M.crc32(rfBytes),e.crc);
 const raw=pp.length?""")
src=src.replace('primaryDigest:raw?', 'rf:[rfIndex,rfBytes.toString(\'base64\')],primaryDigest:raw?')
(T/'read.cjs').write_text(src)
