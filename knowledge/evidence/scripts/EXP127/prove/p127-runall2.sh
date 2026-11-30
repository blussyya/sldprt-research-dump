#!/bin/bash
# Follow-ups after p127-runall.sh: the row v=1 peak with all station parameters, and the mirror face.
cd /home/user/sldprt-research-dump/knowledge/evidence/scripts/EXP127/prove
until [ -f out/runall.done ]; do sleep 10; done
node p127-peak.js 2664 out/fit-78cfd94-2664.json 1 0.9688 0.9700 > out/peak-2664-78cfd94-v1-narrow.out 2>&1
node p127-peak.js 13194 out/fit-78cfd94-13194.json 1 0.955 0.985 > out/peak-13194-78cfd94-v1.out 2>&1
node p127-peak.js 13194 out/fit-78cfd94-13194.json 0 0.955 0.985 > out/peak-13194-78cfd94-v0.out 2>&1
node p127-convref.js 13194 out/fit-78cfd94-13194.json 1e-3 > out/convref-13194-78cfd94.out 2>&1
echo done > out/runall2.done
