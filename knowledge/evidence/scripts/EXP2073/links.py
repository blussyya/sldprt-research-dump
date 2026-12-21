from pathlib import Path
import subprocess,sys
S=Path(sys.argv[1])
r=subprocess.check_output([sys.executable,'-B',str(S/'EXP2039/inject.py'),str(S)],text=True)
r=r.replace("if(code!==2)return null;", "if(code!==3||surfaces[0]?.name!=='BLEND_BOUND')return null;")
r=r.replace("surfaces[1].values.blend","ptr(surfaces[0],'blend')").replace("const selector=surfaces[1].values.boundary;", """const selector=surfaces[0].values.boundary, at=S.get(surfaces[0].index+':BLEND_BOUND.boundary');
    assert(at?.kind==='n'&&at.end-at.start===2&&selector===xt.readInt16BE(at.start));""")
r=r.replace("===surfaces[0].index","===surfaces[1].index")
print(r,end='')
