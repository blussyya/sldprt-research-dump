from pathlib import Path
import sys
s=Path(sys.argv[1]);t=(s/'EXP2034/native.cjs').read_text()
a=t[:t.index('function names')]
a=a[:a.index('for(const [h,i,code')]+'''
for(const [h,i,code,cfg,p,top,rfSHA256,kind] of JSON.parse(fs.readFileSync(IN)).rows){
 const v=W.get(h)??[];v.push({h,i,code,cfg,p,top,rfSHA256,kind});W.set(h,v);
}
'''+a[a.index('function readStates'):]
a=a.replace('pending.push([g.id,[...M.values()]])','pending.push([{id:g.id,to:g.to,prev:g.prev,fork:g.header[4]},[...M.values()]])')
z=t[t.index('for(const rel'):t.index('   const {a,z,code}=rr;')]
d=Path(__file__).resolve().parent
print(a+(d/'native.inc').read_text()+z+(d/'finish.inc').read_text(),end='')
