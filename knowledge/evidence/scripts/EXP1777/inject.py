from pathlib import Path
import sys
base = Path(sys.argv[1]).read_text()
needle = '   associations.push([n.index'
assert base.count(needle) == 1
extra = """   if(p===1){
      const si=span(b,'self_int');
      if(!(si&&si.start>=b.start&&si.end<=b.end&&si.end===si.start+1))throw Error('self_int extent');
      const code=xt.readUInt8(si.start);
      if(code!==b.values.self_int)throw Error('self_int raw mismatch');
      const bounded=ordinary&&expanded===nv+2&&nk===nv&&nv>=2&&nv<=128&&!periodic&&
        coreMult[0]===2&&coreMult.at(-1)===2&&coreMult.slice(1,-1).every(x=>x===1)&&
        (rational?(dm===3||dm===4):(dm===2||dm===3))&&cv.value.every(Number.isFinite);
      associations.push([n.index,a.index,b.index,si.start,code,nv,dm,Number(Boolean(closed)),Number(Boolean(rational)),bounded,bounded?cv.value:null,bounded?coreKnots:null]);
   }
"""
line = next(x for x in base.splitlines() if x.startswith(needle))
sys.stdout.write(base.replace(line,extra).replace('return {counts,roles:roles.sort((a,b)=>a[0]-b[0]),associations};','return {counts,associations};'))
