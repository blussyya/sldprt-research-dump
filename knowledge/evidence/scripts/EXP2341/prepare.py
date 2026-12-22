from pathlib import Path
import json,lzma,sys
s,t=map(Path,sys.argv[1:])
prior=json.loads(lzma.decompress((s/'EXP2048/census.json.xz').read_bytes()))
rows=[r for r in prior['rows'] if r['cfgProof']['headerSelector'] and r['cfgProof']['flagSelector'] and len(r['local'])==2]
assert len(rows)==2 and {r['h'][:8] for r in rows}=={'34fe5ff1','a4ecc6f5'}
base=json.loads(lzma.decompress((s/'EXP1448/checked.json.xz').read_bytes()))
rows=[r for r in rows if r['h'].startswith('a4ecc6f5')]
(t/'scope').write_text(json.dumps(dict(screen=prior['screen'],basis=prior['basis'],rows=[r for r in base['rows'] if r['h'] in {x['h'] for x in rows}])))
src=(s/"EXP2048/replay-archive.cjs").read_text()
before='function parseLocal(data){'
extra="""function rawAttributes(bytes,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),rows=[];
 for(const a of g.nodes){
  if(a.type!==81||N.get(a.values.owner)?.type!==12)continue;
  const d=N.get(a.values.definition),i=N.get(d?.values.identifier),k=i?.values.string;
  if(d?.type!==80||i?.type!==79||!['ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const vs=a.values.fields.map(x=>N.get(x)).filter(x=>x?.type===82);
  assert(vs.length===1&&vs[0].values.values.length===1);
  const v=vs[0],f=g.spans.find(x=>x.node===v.index&&x.label==='INT_VALUES.values');
  assert(f&&f.end-f.start===4);
  const value=g.header.littleEndian?bytes.readInt32LE(f.start):bytes.readInt32BE(f.start);
  assert.equal(value,v.values.values[0]);rows.push([a.values.owner,k,f.start,value]);
 }
 return rows;
}
"""
assert src.count(before)==1
src=src.replace(before,extra+(Path(__file__).parent/'inspect.inc').read_text()+before).replace('refusal:!g,scope:', 'refusal:!g,rawAttributes:g?rawAttributes(bytes,g):null,geometry:g&&sha(bytes)=== "9306a702f5597cdc9b2f831079158ae65a5263b0bf4cc92c3e265c3acfb7ac01"?geometry(bytes,g):null,scope:')
(t/'read.cjs').write_text(src)
