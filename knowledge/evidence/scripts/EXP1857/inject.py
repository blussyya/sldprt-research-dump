from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a=' return {owner:body.index'
assert s.count(a)==1
s=s.replace(a,Path(sys.argv[2]).read_text()+a).replace("list:list.index,block:block.index,counts:","list:list.index,block:block.index,head,unknown,counts:")
print(s,end='')
