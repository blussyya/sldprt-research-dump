from pathlib import Path
import subprocess
import sys

S,D=map(Path,sys.argv[1:])
b=subprocess.check_output([sys.executable,'-B',str(S/'EXP2271/make.py'),str(S)],text=True)
b=b.replace("const width={n:2,d:4,l:1}[kind];","const width={n:2,d:4,l:1,u:1}[kind];")
m=(D/'inspect.inc').read_text()
a=' return {counts,found};'
assert m.count(a)==1 and m.startswith(' const node=')
m=m.replace(a,"""
 const cases={},examples={};
 for(const x of found){
   const [I,j,C,n,at,L,form,LAt,sz,code,types,own,rev,wrong,owner,edge,fin,eq,where]=x;
   const key=[j,form,own,where.length,types.join('/'),owner,fin.length,eq.some(Boolean)].join('|');
   cases[key]=(cases[key]??0)+1;
   if(form==='L'&&!own){
     const k=[j,where.length,types.join('/')].join('|');
     if(!examples[k])examples[k]=x;
   }
 }
 return {counts,cases,examples};
""".rstrip())
footer=(S/'EXP2271/finish.inc').read_text()
print(b+m+footer[footer.index('\nconst out=[];'):],end='')
