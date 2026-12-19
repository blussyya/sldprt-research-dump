"""Read extracted streams from the available digest-checked fixture maps."""
from collections import defaultdict
import gzip
import hashlib
import json
import zlib


def inputs(root, maps):
    for folder in ('new', 'online', 'original'):
        paths = sorted((root / ('test files ' + folder)).rglob('*'))
        for path in paths:
            if path.suffix.lower() != '.sldprt' or 'not-a-part' in path.parts:
                continue
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            map_path = maps / (digest + '.json.gz')
            if not map_path.is_file():
                continue
            with gzip.open(map_path, 'rt') as fh:
                index = json.load(fh)
            assert index['sha'] == digest and index['size'] == len(data)
            chunks = defaultdict(list)
            for start, end, kind, *ids in index['spans']:
                if kind == 'deflate':
                    chunks[ids[0]].append((0, zlib.decompress(data[start:end], -15)))
                elif kind in ('stream', 'miniStream'):
                    chunks[ids[0]].append((ids[1], data[start:end]))
            for stream in index['streams']:
                stream['data'] = b''.join(part for _, part in sorted(chunks[stream['id']]))
                assert stream['n'] == len(stream['data'])
            yield index
