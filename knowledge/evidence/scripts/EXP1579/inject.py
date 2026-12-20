"""Reuse the exact native polygon loop and ownership checks."""
from pathlib import Path
import subprocess,sys
b=subprocess.check_output([sys.executable,'-B',sys.argv[1],sys.argv[2],sys.argv[3]],text=True)
b=b.split('const out=[];\nfor(const [group,root]')[0].replace("if(extended?.status==='strict simple-loop containment'){","if(geom.length>1&&extended?.status==='strict simple-loop containment'){")
print(b+Path(sys.argv[4]).read_text())
