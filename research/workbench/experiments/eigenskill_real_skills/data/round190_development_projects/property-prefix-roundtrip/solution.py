def roundtrip_ok(items,encoded):
    return all(s in encoded for s in items)
