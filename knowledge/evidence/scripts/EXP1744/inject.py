"""Export the raw support spans for the local comparison and write no fixture values."""
from pathlib import Path
import sys
p=Path(sys.argv[1]).read_text()
old='raw[key]={at:range.start,end:range.end};'
new="raw[key]={at:range.start,end:range.end,word:words(range.start,range.end)};"
assert p.count(old)==1
sys.stdout.write(p.replace(old,new))
