from pathlib import Path
import sys

source, bounds, circle = map(Path, sys.argv[1:])
base = source.read_text().split("const records=[];")[0]
print(base, bounds.read_text(), circle.read_text(), "}", sep="\n")
