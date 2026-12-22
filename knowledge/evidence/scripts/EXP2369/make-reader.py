from pathlib import Path
import sys
S=Path(sys.argv[1]);t=(S/'EXP1557/read.cjs').read_text()
a=t.index('const appropriate=');z=t.index(';',a)+1
t=t[:a]+r'const appropriate=/^(?:(?:Contents\/)?(?:CMgr|CMgrHdr2|Header2|Config-[0-9]+-ModelHeader)|(?:_MO_VERSION_[0-9]+\/)?History)$/i;'+t[z:]
a='JSON.stringify([h,code,rows])'
assert t.count(a)==1
t=t.replace(a,r'JSON.stringify([h,code,rows,all.flatMap(x=>{const m=/^(?:Contents\/)?Config-([0-9]+)-Partition$/i.exec(x.name);return m?[+m[1]]:[];})])')
print(t,end='')
