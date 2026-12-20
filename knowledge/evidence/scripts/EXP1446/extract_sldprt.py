"""Keep only regular SLDPRT entries from the pinned public fixture archive."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys

src, root = map(Path, sys.argv[1:])
assert src.stat().st_size == 686872588
with src.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest() == (
        '43d1616b12216e755d777e8ccf88c852f585df62fc9d80d7e3a01427a59eca6f')
root.mkdir()
L = c.CDLL('libarchive.so.13')
def api(name, args, value):
    f = getattr(L, name)
    f.argtypes, f.restype = args, value
    return f
ptr = c.c_void_p
new = api('archive_read_new', [], ptr)
rar = api('archive_read_support_format_rar', [ptr], c.c_int)
rar5 = api('archive_read_support_format_rar5', [ptr], c.c_int)
open_file = api('archive_read_open_filename', [ptr, c.c_char_p, c.c_size_t], c.c_int)
next0 = api('archive_read_next_header', [ptr, c.POINTER(ptr)], c.c_int)
skip = api('archive_read_data_skip', [ptr], c.c_int)
data = api('archive_read_data', [ptr, ptr, c.c_size_t], c.c_ssize_t)
finish = api('archive_read_free', [ptr], c.c_int)
error = api('archive_error_string', [ptr], c.c_char_p)
name = api('archive_entry_pathname', [ptr], c.c_char_p)
size = api('archive_entry_size', [ptr], c.c_int64)
mode = api('archive_entry_filetype', [ptr], c.c_uint)
def check(status):
    if status != 0:
        raise RuntimeError((status, error(a)))

a = new()
assert a
check(rar(a))
check(rar5(a))
check(open_file(a, str(src).encode(), 2**20))
e = ptr()
box = c.create_string_buffer(2**20)
count, total, out = 0, 0, {}
try:
    while (res := next0(a,c.byref(e))) != 1:
        check(res)
        filename = name(e)
        if not filename or not filename.lower().endswith(b'.sldprt') or mode(e) != 0o100000:
            check(skip(a))
            continue
        count += 1
        n = size(e)
        assert 0 < n <= 2**26 and count <= 1100
        content = bytearray()
        while (k := data(a,box,len(box))) > 0:
            assert len(content)+k <= n
            content.extend(box.raw[:k])
        if k < 0:
            check(k)
        assert len(content) == n
        total += n
        assert total <= 2**31
        h = hashlib.sha256(content).hexdigest()
        if h not in out:
            (root/(h+'.sldprt')).write_bytes(content)
            out[h] = n
finally:
    finish(a)
assert count == 1000
print(json.dumps(dict(records=sorted(out.items()), members=count, bytes=total),separators=(',',':')))
