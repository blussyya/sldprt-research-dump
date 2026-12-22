from pathlib import Path
import sys
P,Q=map(Path,sys.argv[1:3])
src=P.read_text()
a="   const l0=get(I,'start','LIMIT'),l1=get(I,'end','LIMIT');"
before,after=src.split(a)
needle='limits:[a??null,b??null],terminals'
assert after.count(needle)==1
print(before+Q.read_text()+a+after.replace(needle,needle+',incident:link.map(v=>incident(v[4]))'),end='')
