from pathlib import Path
import sys
p=Path(sys.argv[1]).read_text()
assert p.count("'CONE/CYLINDER'")==1
p=p.replace("'CONE/CYLINDER'","'CYLINDER/CYLINDER'")
needle="   hit.push({...base,reason:'verified pair',sv,body:B.index,fins:link,"
assert p.count(needle)==1
p=p.replace(needle,"""
   if(![11,45].includes(E.index))continue;
   const R=N.get(165), RE=N.get(159), Other=N.get(149);
   assert(R?.name==='CIRCLE'&&RE?.name==='EDGE'&&get(RE,'curve')===R&&get(R,'owner')===RE);
   assert(Other?.name==='EDGE'&&get(Other,'owner')===B&&get(RE,'owner')===B);
   const ring=[
      ['centre',24],['normal',24],['x_axis',24],['radius',8],
   ].map(([k,d])=>raw(R,k,d).toString('hex'));
   hit.push({...base,reason:'verified pair',sv,body:B.index,fins:link,ring,""")
print(p,end='')
