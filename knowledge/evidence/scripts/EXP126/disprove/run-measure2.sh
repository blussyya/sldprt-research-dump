#!/bin/bash
# Independent measurements of the fit2 runs (other crease-blend faces and their contact edges).
SC=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/disprove126
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP126/disprove
for J in fit2-ddbfd8f fit2-scratch; do
  node measure-edge-Bgen.js $SC/$J.json 11178 600 13093
  node measure-edge-Bgen.js $SC/$J.json 11184 600 13121
  node measure-edge-Bgen.js $SC/$J.json 1204 600 2611
  node measure-edge-Bgen.js $SC/$J.json 1539 600 3343
done
for F in 13093 13121 2611 3343; do node measure-face-Bgen.js $SC/fit2-ddbfd8f.json $F 200 6; done
