def can_commit(read_versions,current_versions,writes):
    return all(current_versions.get(k)==v for k,v in read_versions.items() if k in writes)
