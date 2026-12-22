from pathlib import Path
import sys
p=Path(sys.argv[1]);a=p.read_text()
key='exec(compile(Path(__file__).with_name(\'shared.inc\').read_text(), \'shared.inc\', \'exec\'))'
assert a.count(key)==1
print(a[:a.index(key)],end='')
