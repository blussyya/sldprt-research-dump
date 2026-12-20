"""Reuse raw shell, loop and direct LINE guards without exporting geometry."""
from pathlib import Path
import subprocess,sys
b=subprocess.check_output([sys.executable,'-B',*sys.argv[1:6]],text=True)
print(b.split('const result=[];\nfor(const [group,root]')[0])
print(Path(sys.argv[6]).read_text())
