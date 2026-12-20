"""Add typed adjacent support evidence to the pinned EXP1706 archive reader."""
from pathlib import Path
import sys

p,q=map(Path,sys.argv[1:])
s=p.read_text()
a=' const row=[];'
b='    multSpan:[raw.start,raw.end],controlNode:cn.index,knotNode:kn.index,multNode:mn.index});'
assert s.count(a)==s.count(b)==1
s=s.replace(a,q.read_text()+a)
s=s.replace(b,'    multSpan:[raw.start,raw.end],controlNode:cn.index,knotNode:kn.index,multNode:mn.index,\n    supportEvidence:faceIds.slice().reverse().map(f=>supportEvidence(f,body.index))});')
sys.stdout.write(s)
