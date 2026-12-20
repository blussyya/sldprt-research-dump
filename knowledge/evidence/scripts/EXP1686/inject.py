"""Run the independent edited-transmit framing reader on archive frames."""
import sys
from pathlib import Path

local=Path(sys.argv[1]).read_text()
grab=local[local.index('function inspect('):local.index('let oleLib;')]
start=grab.index(' const k=key(r.h,r.stream,r.frame)')
stop=grab.index('\n}',start)
grab=grab[:start]+""" for(const [a,z,label] of marks)bump(families,label,z-a);
 return marks;
"""+grab[stop:]
archive=Path(sys.argv[2]).read_text()
a=archive.index('function measure(')
b=archive.index('async function main()',a)
archive=archive[:a]+"""const controls={shiftedNodeWitnesses:0,shiftedNodeMatches:0,oppositeEndianNodeWitnesses:0,oppositeEndianNodeMatches:0};
"""+grab+archive[b:]
a=archive.index('        const {out,frame,refusals}=measure')
b=archive.index('        rows.push(r);',a)
archive=archive[:a]+"""        if(g.header.littleEndian||g.header.isBase){bump(outcomes,'other native header form');continue;}
        const field=inspect(t,g,{schema:g.header.schema});
        if(field.length)bump(counts,'frames with checked syntax');
        bump(counts,'typed bytes',field.reduce((n,s)=>n+s[1]-s[0],0));
        bump(counts,'typed spans',field.length);
        const r={h,i,c,a,end,rf:rf??=sha(b),width:t.length,expanded:sha(t),schema:g.header.schema,spanDigest:sha(JSON.stringify(field))};
        if(MODE==='orig')r.fields=field;
"""+archive[b:]
archive=archive.replace('const counts={},families={},rows=[],byVersion={},controls={},outcomes={};','const counts={},families={},rows=[],byVersion={},outcomes={};')
sys.stdout.write(archive)
