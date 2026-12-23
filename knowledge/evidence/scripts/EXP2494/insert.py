from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text()
block = Path(__file__).with_name("cell.inc").read_text()
marker = "                cross=[]\n"
assert source.count(marker) == 1
indent = " " * 16
text = source.replace(marker, "".join(indent + line + "\n"
                                       for line in block.splitlines()) + marker)
compile(text, "EXP2491 with EXP2494 check", "exec")
print(text, end="")
