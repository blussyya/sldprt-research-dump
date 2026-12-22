from pathlib import Path
import sys
s=Path(sys.argv[1]);t=(s/'EXP2034/native.cjs').read_text()
a=t[:t.index('function names')]
a=a.replace('[h,i,code,cfg,a,z,rfSHA256]','[h,i,code,cfg,a,z,rfSHA256,tail,zeroDoc]').replace('{h,i,code,cfg,a,z,rfSHA256}','{h,i,code,cfg,a,z,rfSHA256,tail,zeroDoc}')
z=t[t.index('for(const rel'):t.index('   assert(b.subarray')]
z=z.replace('&&z-a===44','&&[18,22,26].includes(z-a)')
z=z.replace("  const scope=own.length===1?parsed(own[0]):[];","""  const scope=own.length===1?parsed(own[0]):[];
  const sib=phys.filter(x=>/^(?:Contents\\/)?Config-(\\d+)-Partition$/i.test(x.name)&&Number(/Config-(\\d+)-Partition/i.exec(x.name)[1])!==cfg);
""")
d=Path(__file__).resolve().parent
print(a+(d/'native.inc').read_text()+z+(d/'finish.inc').read_text(),end='')
