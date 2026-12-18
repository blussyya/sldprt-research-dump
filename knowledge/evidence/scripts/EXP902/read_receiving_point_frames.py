"""Use the checked sketch placement rule on counted receiving point records."""
from pathlib import Path
import json
import lzma
import sys
from tempfile import TemporaryDirectory

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP897'))
from read_receiving_arc_frames import scan

def main(root,maps,point_records):
    rows=json.loads(lzma.decompress(Path(point_records).read_bytes()))
    for row in rows['rows']:
        row['arc']=row['archiveRecordId']
    with TemporaryDirectory() as directory:
        data=Path(directory)/'receiver-offsets.json'
        data.write_text(json.dumps(rows))
        print(json.dumps(scan(root,maps,data),indent=2))

if __name__=='__main__':
    main(*sys.argv[1:])
