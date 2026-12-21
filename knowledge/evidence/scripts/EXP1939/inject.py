from pathlib import Path
import subprocess
import sys

scripts = Path(sys.argv[1])
here = Path(__file__).parent
base = subprocess.check_output([
    sys.executable, '-B', str(scripts / 'EXP1914/make.py'),
    str(scripts), str(scripts / 'EXP1875')
], text=True)
print(base.split("const order=['46c25b07','069983f5'];")[0])
print((scripts / 'EXP1923/sector.inc').read_text())
print((here / 'distances.inc').read_text())
print((here / 'screen.inc').read_text())
