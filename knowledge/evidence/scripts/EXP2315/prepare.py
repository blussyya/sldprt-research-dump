from pathlib import Path
import subprocess
import sys

scripts, previous = map(Path, sys.argv[1:3])
mode = sys.argv[3]
inspector = subprocess.check_output(
    [sys.executable, '-B', str(previous / 'prepare.py'), str(scripts)],
    text=True,
)
old = "  if(roster.length<2)continue;"
new = """  if(roster.length===1){
   const f=N.get(roster[0]),s=N.get(id);
   const kind=p=>!p?'unchecked slot':p.value===0?'null':p.value===f.index?'self':
      (N.get(p.value)?.name??'missing atom');
   const ps=['owner','next_on_surface','previous_on_surface'].map((k,j)=>pointer(j?f:s,k));
   const forms=ps.map(kind);
   const label=[s.name,...forms].join('|');
   single.set(label,(single.get(label)??0)+1);
   const key=forms.join('|');
   if(!examples.has(key))
    examples.set(key,[id,f.index,s.name,forms,ps.map(p=>p?[p.value,p.start,p.end]:null)]);
   continue;
  }
"""
assert inspector.count(old)==1
inspector=inspector.replace(old,new.rstrip()).replace(
    " const faces=g.nodes.filter",
    " const single=new Map(),examples=new Map();\n const faces=g.nodes.filter",1,
).replace(
    " return {counts,found};",
    " return {counts,found,single:Array.from(single).sort(),examples:Array.from(examples).sort()};",1,
)
if mode=='optional':
    head=(scripts/'EXP1776/inspect.inc').read_text().split(' const all=g.nodes.filter',1)[0]
    inspector=head+inspector.split('\nconst out=[];',1)[0]+'\n'
print(inspector,end='')
