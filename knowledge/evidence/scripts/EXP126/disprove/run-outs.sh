#!/bin/bash
# Re-run the quick measurements with their output kept next to the scripts.
SC=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/disprove126
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP126/disprove
node control-geo.js > control-geo.out 2>&1
node control-spine5689.js > control-spine5689.out 2>&1
node control-B.js > control-B.out 2>&1
node control-Bgen.js 13171 13121 2611 3343 > control-Bgen.out 2>&1
node claim3-charts.js 5689,17190,16794,16795 > claim3-charts.out 2>&1
node claim3-chart6.js > claim3-chart6.out 2>&1
node claim3-converter-feet.js > claim3-converter-feet.out 2>&1
node tend.js 2664 > tend-2664.out 2>&1
for J in fit-ddbfd8f fit-d5667a7 fit-h-away fit-h-ab; do node compare-spine.js $SC/$J.json 2664; done > compare-spine.out 2>&1
for T in $SC/d5667a7 $SC/h-ab $SC/h-away /home/user/solidworks-converters; do R=$T node feet-test.js; done > feet-test.out 2>&1
for J in fit-d5667a7 fit-h-ab fit-h-away; do node measure-face-A2.js $SC/$J.json 2664 100 6; done > face2664-other-trees.out 2>&1
node measure-face-A2.js $SC/fit-ddbfd8f.json 13194 100 6 > face13194-ddbfd8f.out 2>&1
node face2664-end.js $SC/fit-ddbfd8f.json > face2664-end.out 2>&1
node face2664-start.js $SC/fit-ddbfd8f.json > face2664-start.out 2>&1
for J in fit-ddbfd8f fit-d5667a7 fit-h-away; do node measure-edge-A.js $SC/$J.json 1371 2664 1000; node measure-edge-A.js $SC/$J.json 1364 2664 1000; done > edges-2664.out 2>&1
for J in fit-ddbfd8f fit-scratch; do for E in 11196 11197 11180; do node measure-edge-B.js $SC/$J.json $E 1000; done; done > edges-15483.out 2>&1
for J in fit-ddbfd8f fit-scratch; do for E in 11196 11197; do node edge-on-surface.js $SC/$J.json $E 13171; done; node edge-on-surface.js $SC/$J.json 11180 13093; done > edge-on-surface.out 2>&1
node edge-on-surface-prof.js $SC/fit-ddbfd8f.json 1371 2664 1000 >> edge-on-surface.out 2>&1
node edge-on-surface-prof.js $SC/fit-ddbfd8f.json 1364 2664 1000 >> edge-on-surface.out 2>&1
for J in fit-ddbfd8f fit-scratch; do node measure-face-B.js $SC/$J.json 13171 300 6; node measure-face-B.js $SC/$J.json 13093 300 6; done > faces-15483.out 2>&1
cp $SC/*.log . 2>/dev/null
echo outs done > $SC/outs.done
