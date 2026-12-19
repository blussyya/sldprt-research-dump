'use strict';
const fs=require('node:fs');
const assert=require('node:assert/strict');
const [sourceReport,gridReport]=process.argv.slice(2);
function rows(n){return fs.readFileSync(n,'utf8').split(/\n/).filter(Boolean).map(JSON.parse);}
const measured=new Map(rows(gridReport).filter(r=>r[3]==='sphere').map(r=>[r[0],r]));
for(const row of rows(sourceReport)){
    const chart=measured.get(row.sha);
    if(chart)assert.equal(chart[1],row.schema);
    const record={...row,saved:null};
    if(row.status==='predicted'&&chart){
        const g=chart[4],U=g.M,V=g.K-1;
        record.saved={counts:[U,V],fine:U>68,odd:U%2!==0,
            exactPrediction:!g.miss&&row.splitCounts[0]===U&&row.splitCounts[1]===V,
            distinctAddresses:g.distinct??null,triangles:g.observed??null,
            risingDiagonals:g.positive??null,fallingDiagonals:g.negative??null,
            gridStatus:g.miss??'complete'};
    }
    console.log(JSON.stringify(record));
}
