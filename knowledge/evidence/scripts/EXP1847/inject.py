from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
start="const wanted=new Map();"
s=s.replace(start,"picks.splice(0,picks.length,...picks.filter(r=>r[0].startsWith('a4ecc6f5')&&r[2]===0&&r[13]===1));\nassert.equal(picks.length,24);\n"+start)
m="   groups.push({top,"
assert s.count(m)==1
print(s.replace(m,Path(__file__).with_name('geometry.inc').read_text()+'\n'+m.replace('{top,','{geom,top,')),end='')
