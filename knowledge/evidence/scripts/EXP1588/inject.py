"""Reuse the exact planar loops and raw prism shell bindings."""
from pathlib import Path
import subprocess,sys
s=subprocess.check_output([sys.executable,'-B',*sys.argv[1:6]],text=True)
print(s.split('const result=[];\nfor(const [group,root]')[0])
print(Path(sys.argv[6]).read_text())
