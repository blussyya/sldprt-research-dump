#!/bin/bash
# Fit faces 2664, 13194, 13093 on both commits, one at a time.
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/prove
mkdir -p out
for f in 2664 13194 13093; do
  node fitdump.js /home/user/solidworks-converters $f out/fit-78cfd94-$f.json 2>&1 | tee -a out/fits.log
  node fitdump.js /tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove127/c7c6e777 $f out/fit-7c6e777-$f.json 2>&1 | tee -a out/fits.log
done
