from pathlib import Path
import sys
s=Path(sys.argv[1]);t=(s/'EXP2034/native.cjs').read_text()
a=t[:t.index('function names')]
a=a[:a.index('for(const [h,i,code')]+'''
for(const r of JSON.parse(fs.readFileSync(IN))){
 if(r.h.startsWith('0739c559')||r.own.namedAtom>0&&r.adjacent==='zero'&&!r.own.shift.some(Boolean)){
   const v=W.get(r.h)??[];v.push(r);W.set(r.h,v);
 }
}
'''+a[a.index('function readStates'):]
a=a.replace('pending.push([g.id,[...M.values()]])','pending.push([{id:g.id,to:g.to,prev:g.prev,fork:g.header[4]},[...M.values()]])')
z=t[t.index('for(const rel'):t.index('   const {a,z,code}=rr;')]
z=z.replace("  const scope=own.length===1?parsed(own[0]):[];",r"""  const scope=own.length===1?parsed(own[0]):[];
  const siblings=phys.filter(x=>/^(?:Contents\/)?Config-([0-9]+)-Partition$/i.test(x.name)&&Number(/Config-([0-9]+)-Partition/i.exec(x.name)[1])!==cfg);
""")
d=Path(__file__).resolve().parent
print(a+(d/'native.inc').read_text()+z+(d/'finish.inc').read_text(),end='')
