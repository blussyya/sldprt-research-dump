import json
import sys
new=json.load(open(sys.argv[1]))
old=json.load(open(sys.argv[2]))
for file in new:
    for body in file['groups']:
        body.pop('top')
assert new==old
