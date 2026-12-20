"""Verify the decimal spellings with an independent binary64 parser."""
import json
import struct
import sys

words=0
signedZeros=0
for line in sys.stdin:
    for hx,token in json.loads(line):
        assert struct.pack('>d',float(token)).hex()==hx
        words+=1
        signedZeros+=hx=='8000000000000000'
assert words==3572004 and signedZeros==153411
print(json.dumps(dict(finiteWords=words,negativeZeros=signedZeros,witnessParser='Python float + struct.pack'),
    sort_keys=True,separators=(',',':')))
