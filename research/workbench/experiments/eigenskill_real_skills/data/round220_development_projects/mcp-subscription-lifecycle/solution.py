def subscriptions(events):
    current=set()
    for kind,uri in events:
        if kind=="subscribe":current.add(uri)
        elif kind=="unsubscribe":current.discard(uri)
    return sorted(current)
