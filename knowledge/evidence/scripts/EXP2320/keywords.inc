def keyword_pairs(b,n):
    if n.lower().endswith('__zlb'):
        if len(b)<32 or b[:16]!=bytes.fromhex('231dd571da8148a2a85898b21b89ef99'):return {}
        u,z=struct.unpack_from('<II',b,16)
        if z+32!=len(b) or any(b[-8:]) or not 0<u<128<<20:return {}
        d=zlib.decompressobj()
        b=d.decompress(b[24:24+z],u+1)
        if len(b)!=u or not d.eof or d.unused_data or d.unconsumed_tail:return {}
    return [((int(q.get('id')),q.get('Name')),(q.get('Type') or q.tag).lower())
            for q in xml(dict(data=b,type='KeyWords')) if q.get('id','').isdigit() and q.get('Name')]
