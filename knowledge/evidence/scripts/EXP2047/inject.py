from pathlib import Path
import subprocess,sys
s,d=map(Path,sys.argv[1:])
b=subprocess.check_output([sys.executable,'-B',str(s/'EXP1875/make.py'),str(s),str(s/'EXP1843')],text=True)
print(b[:b.index('const reports=[];')])
c=(s/'EXP1972/whole.inc').read_text()
c=c[:c.index(' assert(top.regions===2')]
key="  assert(ptr(surface,'owner')===F0.index);"
assert c.count(key)==1
c=c.replace(key,'''  const head=get(surface,'owner');
  assert(head?.type===14&&ptr(head,'surface')===surface.index);
  const all=g.nodes.filter(n=>n.type===14&&ptr(n,'surface')===surface.index).map(n=>n.index);
  if(all.length>1){
   const set=new Set;let f=head;
   do{
    assert(f?.type===14&&!set.has(f.index)&&ptr(f,'surface')===surface.index);
    set.add(f.index);
    const a=get(f,'next_on_surface');
    assert(a?.type===14&&ptr(a,'previous_on_surface')===f.index);
    f=a;
   }while(f.index!==head.index);
   assert(same([...set],all)&&set.has(F0.index));
  }else assert(F0.index===head.index);
''')
print(c)
print((d/'whole-tail.inc').read_text())
print((d/'selected.inc').read_text())
