def valid_chunks(original, chunks, size):
    return [x for c in chunks for x in c] == original
