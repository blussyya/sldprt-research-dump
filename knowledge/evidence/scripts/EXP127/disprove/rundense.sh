#!/bin/bash
# Dense looks at the stretches where the 78cfd94 rows come closest to the bar.
D=/home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/disprove; O=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out
P="/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt"; C=/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-78cfd94
cd $D
UR=0.94,1,2e-5 timeout 3000 node measure.js $C "$P" 2664 $O/fit-c78-2664.json $O/march-2664.json $O/dense-c78-2664-L.json > out/dense-c78-2664-L.txt 2>&1
UR=0.15,0.28,5e-5 timeout 3000 node measure.js $C "$P" 2664 $O/fit-c78-2664.json $O/march-2664.json $O/dense-c78-2664-mid.json > out/dense-c78-2664-mid.txt 2>&1
UR=0.0015,0.004,1e-6 timeout 3000 node measure.js $C "$P" 2664 $O/fit-c78-2664.json $O/march-2664.json $O/dense-c78-2664-v2017.json > out/dense-c78-2664-v2017.txt 2>&1
UR=0.5,0.56,2e-5 timeout 3000 node measure.js $C "$P" 13093 $O/fit-c78-13093.json $O/march-13093.json $O/dense-c78-13093.json > out/dense-c78-13093.txt 2>&1
UR=0.5,0.56,2e-5 timeout 3000 node measure.js $C "$P" 13093 $O/fit-c7c-13093.json $O/march-13093.json $O/dense-c7c-13093.json > out/dense-c7c-13093.txt 2>&1
for f in c78-2664 c7c-2664 c78-13093 c7c-13093; do id=${f#*-}; timeout 3000 node radial.js $C "$P" $id $O/fit-$f.json $O/march-$id.json 2000 > out/radial-$f.txt 2>&1; done
echo done > out/dense-done.txt
