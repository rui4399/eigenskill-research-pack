def replay(events):
    return sum(delta for key,delta in events)
