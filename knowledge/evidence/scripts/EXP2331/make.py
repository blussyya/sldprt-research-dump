from pathlib import Path
import sys
s=Path(sys.argv[1])
src=(s/'EXP2034/native.cjs').read_text()
start=src[:src.index('function names')]
start=start.replace('[h,i,code,cfg,a,z,rfSHA256]','[h,i,code,cfg,a,z,rfSHA256,shortComparators]').replace('{h,i,code,cfg,a,z,rfSHA256}','{h,i,code,cfg,a,z,rfSHA256,shortComparators}')
body=src[src.index('for(const rel'):src.index('   assert(b.subarray')]
body=body.replace("  const scope=own.length===1?parsed(own[0]):[];","""  const scope=own.length===1?parsed(own[0]):[];
  const sib=phys.filter(x=>x!==e&&/^(?:Contents\\/)?Config-(\\d+)-Partition$/i.test(x.name)&&Number(/Config-(\\d+)-Partition/i.exec(x.name)[1])!==cfg);""").replace('&&z-a===44','&&z-a===86')
d=Path(__file__).resolve().parent
print(start+(d/'geom.inc').read_text()+body+(d/'finish.inc').read_text(),end='')
