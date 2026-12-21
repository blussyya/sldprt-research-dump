from pathlib import Path
import sys
p,d=map(Path,sys.argv[1:])
s=(p/'EXP1730/read.cjs').read_text()
s=s[:s.index('function inspect(xt,g,t,proof){')]+(d/'extract.inc').read_text()+'\n'+s[s.index('let oleLib;'):]
s=s.replace('counts.verifiedFrames===289','counts.verifiedFrames===wanted.size')
print(s,end='')
