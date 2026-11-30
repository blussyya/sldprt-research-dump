#!/bin/bash
# Dense second-method checks of face 13093's rows around the largest values found by p127-measure.js.
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/prove
until [ -f out/runall2.done ]; do sleep 10; done
node p127-peak.js 13093 out/fit-78cfd94-13093.json 0 0.531 0.535 > out/peak-13093-78cfd94-v0.out 2>&1
node p127-peak.js 13093 out/fit-78cfd94-13093.json 1 0.531 0.535 > out/peak-13093-78cfd94-v1.out 2>&1
echo done > out/runall3.done
