// Claims 3 and 5: test the rule "Parasolid v = 0 is at support 1 when the blend's spine has sense '+',
// at support 0 when '-'" on the v=0 support found from the trims (c5c part 1 output lines).
// usage: node c5d_rule.js out_file...
const fs=require('fs');
// controls: rules from other header fields, which should fail somewhere if the scan can see a failure
const rules={'spine sense':m=>m.ss>0?1:0,'control: range[0] > 0':m=>m.r0>0?1:0,'control: support-0 sense +':m=>m.s0>0?1:0,'control: type E':m=>m.t==='E'?1:0,'control: always 0':m=>0};
for(const f of process.argv.slice(2)){const rows=[];
  for(const l of fs.readFileSync(f,'utf8').split('\n')){const m=l.match(/blend (\d+) (\w) range (\S+),(\S+) senses (-?1),(-?1) spineSense (-?1) .*votes\): \[(.*)\]/);if(!m)continue;
    const votes=m[8]?m[8].split(',').map(Number):[];rows.push({id:m[1],t:m[2],r0:+m[3],s0:+m[5],ss:+m[7],votes});}
  for(const [name,fn] of Object.entries(rules)){let ok=0,bad=0,none=0;const badL=[];
    for(const r of rows){if(!r.votes.length){none++;continue;}const pred=fn(r);if(r.votes.every(v=>v===pred))ok++;else{bad++;if(badL.length<6)badL.push(r.id);}}
    console.log(f.padEnd(22),name.padEnd(28),'holds on',ok,'fails on',bad,badL.length?'(e.g. '+badL.join(' ')+')':'','| no vote',none);}}
