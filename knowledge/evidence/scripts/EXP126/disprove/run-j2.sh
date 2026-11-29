#!/bin/bash
# Sequential jobs after fit2: the 16 other two-offset blend faces of f666f342 under d5667a7 and
# ddbfd8f, then d5667a7 fits of the crease-blend faces and their contact edges.
SC=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/disprove126
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP126/disprove
FACES="2396 2401 12821 12828 12835 13129 13178 13186 14145 14153 2617 2652 2658 3349 3355 2391"
R=/home/user/solidworks-converters node compare-trees.js $SC/ct-ddbfd8f.json $FACES > $SC/ct-ddbfd8f.log 2>&1
R=$SC/d5667a7 node compare-trees.js $SC/ct-d5667a7.json $FACES > $SC/ct-d5667a7.log 2>&1
R=$SC/d5667a7 node fit-run.js $SC/fit3-d5667a7.json face:13171 face:13093 face:13121 face:2611 face:3343 edge:11196 edge:11197 edge:11180 edge:11178 edge:11184 edge:1204 edge:1539 > $SC/fit3-d5667a7.log 2>&1
echo J2 done > $SC/j2.done
