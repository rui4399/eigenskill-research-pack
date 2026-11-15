def accepted(groups,p,q):
    return bool(groups) and sum(s for s,t in groups)*q>=sum(t for s,t in groups)*p
