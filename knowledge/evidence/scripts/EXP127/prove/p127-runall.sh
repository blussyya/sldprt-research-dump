#!/bin/bash
# The remaining measurements, one after another.
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/prove
node p127-peak.js 2664 out/fit-78cfd94-2664.json 1 0.955 0.985 > out/peak-2664-78cfd94-v1.out 2>&1
node p127-peak.js 2664 out/fit-78cfd94-2664.json 0 0.955 0.985 > out/peak-2664-78cfd94-v0.out 2>&1
node p127-measure.js 2664 out/fit-78cfd94-2664.json > out/measure-2664-78cfd94.out 2>&1
node p127-measure.js 13093 out/fit-78cfd94-13093.json out/fit-7c6e777-13093.json > out/measure-13093.out 2>&1
node p127-measure.js 13194 out/fit-78cfd94-13194.json out/fit-7c6e777-13194.json > out/measure-13194.out 2>&1
node bands.js 2664 out/fit-78cfd94-2664.json 0.9705 > out/bands-2664-78cfd94.out 2>&1
node bands.js 13194 out/fit-78cfd94-13194.json 0.9705 > out/bands-13194-78cfd94.out 2>&1
node bands.js 13194 out/fit-7c6e777-13194.json 0.9705 > out/bands-13194-7c6e777.out 2>&1
node sensitivity-T2.js 2664 > out/sensitivity-T2-2664.out 2>&1
echo all-done > out/runall.done
