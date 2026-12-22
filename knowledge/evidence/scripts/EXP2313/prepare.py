from pathlib import Path
import json,lzma,sys

s,d,t=map(Path,sys.argv[1:])
d0=json.loads((s/'EXP2175/directory.json').read_bytes())
f=json.loads((s/'EXP2175/proof.json').read_bytes())['selected']
assert len(d0['rows'])==27 and len(f)==19
out=[r for r in d0['rows'] if r['h'] not in f]
assert sorted(x['h'][:8] for x in out if not x['admittedInventory'])==['34fe5ff1']
targ={x['h'] for x in out if x['h'][:8] in ('34fe5ff1','47b2b860','c0ef9eb3','c72513ca','ceefa2a9')}
assert len(targ)==5
base=json.load(lzma.open(s/'EXP1448/checked.json.xz'))
take=[r for r in base['rows'] if r['h'] in targ]
assert all(r['group']=='original' and r['sel']['selected']==0 for r in take)
(t/'scope').write_text(json.dumps(dict(screen='no-known-DisplayList residual',basis='EXP2175',rows=take)))
s0=(s/'EXP2048/replay-archive.cjs').read_text()
mark='function parseLocal(data){'
assert s0.count(mark)==1
s0=s0.replace(mark,(d/'inspect.inc').read_text()+'\n'+mark)
p="refusal:!g,scope:"
assert s0.count(p)==1
s0=s0.replace(p,"refusal:!g,diagnostic:g?localProbe(bytes,g):null,scope:")
a=" const a=L.archive(fs.readFileSync(full));"
assert s0.count(a)==1
s0=s0.replace(a,a+"\n assert(!a.names.some(n=>/displaylist/i.test(n)));")
(t/'read.cjs').write_text(s0)
(t/'prior.json').write_text(json.dumps(out))
