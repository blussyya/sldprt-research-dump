"""Replace only the collected frame inspector with the attribute list check."""
from pathlib import Path
import sys
code,body=map(Path,sys.argv[1:3])
old=code.read_text()
if sys.argv[3]=='original':
    beg=old.index('function inspect(xt,g,t,proof){')
    end=old.index('let oleLib;',beg)
    sys.stdout.write(old[:beg]+body.read_text()+old[end:])
else:
    assert sys.argv[3]=='net' and len(sys.argv)==5
    end=old.index('function extract(xt,g){')
    sys.stdout.write(old[:end]+body.read_text()+Path(sys.argv[4]).read_text())
