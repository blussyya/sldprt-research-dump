"""Reuse the pinned exact panel-shell reader with global native IDs."""
import subprocess
from pathlib import Path
import sys

base=subprocess.check_output([sys.executable,'-B',*sys.argv[1:8]],text=True)
print(base.split('const output=[];\nfor(const [group,root]')[0])
coax=Path(sys.argv[8]).read_text().split('\nconst out=[];')[0]
coax='{\n'+coax[coax.index('function maps('):]
print('const coaxCertify = (() => '+coax+'\nreturn certify; })();')
print(Path(sys.argv[9]).read_text())
