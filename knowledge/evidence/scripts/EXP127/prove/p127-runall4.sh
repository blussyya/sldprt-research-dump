#!/bin/bash
# Dense second-method checks of face 13093's 7c6e777 rows around their largest values.
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/prove
until [ -f out/runall3.done ]; do sleep 10; done
node p127-peak.js 13093 out/fit-7c6e777-13093.json 0 0.531 0.536 > out/peak-13093-7c6e777-v0.out 2>&1
node p127-peak.js 13093 out/fit-7c6e777-13093.json 1 0.531 0.536 > out/peak-13093-7c6e777-v1.out 2>&1
echo done > out/runall4.done
