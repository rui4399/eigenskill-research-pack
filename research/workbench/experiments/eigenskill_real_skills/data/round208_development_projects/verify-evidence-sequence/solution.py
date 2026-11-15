def complete(run,last,events):
    return any(r==run and n==last and s=="done" for r,n,s in events)
