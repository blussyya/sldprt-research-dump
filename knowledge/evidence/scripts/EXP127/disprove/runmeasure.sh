#!/bin/bash
# Measure every saved fit, one at a time.
D=/home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/disprove; O=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out
P="/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt"; C=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-78cfd94
cd $D
for tag in c78 c7c; do for f in 2664 13194 13093; do
  timeout 3000 node measure.js $C "$P" $f $O/fit-$tag-$f.json $O/march-$f.json $O/meas-$tag-$f.json 4000 > out/meas-$tag-$f.txt 2>&1
done; done
echo all done > out/meas-done.txt
