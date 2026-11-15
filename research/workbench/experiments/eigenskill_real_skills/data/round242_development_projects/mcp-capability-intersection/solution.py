def negotiate(local,remote):
    return {k:local[k]|remote.get(k,set()) for k in local}
