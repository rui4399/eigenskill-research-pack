def decode_chunks(chunks):
    return ''.join(c.decode('utf-8',errors='ignore') for c in chunks)
