from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(path):
    data=json.loads(lzma.decompress(path.read_bytes()))
    c=Counter()
    fits=defaultdict(Counter)
    for e in data:
        for r in e['rows']:
            c['archivePatches']+=1
            c['archivePatchesWithBox']+=r['storedBox'] is not None
            if len(r['checks'])!=1:
                continue
            w,=r['checks']
            c['usableDisplayWitnesses']+=1
            if w['gridError']>4e-5 or w['endRows']!=w['vertices']:
                continue
            c['regularFaces']+=1
            c['regularTriangles']+=w['triangles']
            for mode,x in w['ordered'].items():
                if mode=='mode' or x is None:
                    continue
                d=fits[mode]
                d['correctCount']+=x['predicted']==w['triangles']
                d['fullFace']+=x['full']
                d['orderedTriangles']+=x['triangles']
            box=w['ordered'].get('archived21')
            if box:
                base=w['ordered']['source']['full']
                c['addedWholeFace']+=box['full'] and not base
                c['lostWholeFace']+=base and not box['full']
    return dict(counts=c, fits=fits)


if __name__=='__main__':
    print(json.dumps({Path(x).name:main(Path(x))for x in sys.argv[1:]},indent=1,sort_keys=True))
