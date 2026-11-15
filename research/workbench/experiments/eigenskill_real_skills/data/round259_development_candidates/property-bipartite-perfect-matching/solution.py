def valid_matching(n,edges,assignment):
    return len(assignment)==n and all((i,r) in edges for i,r in enumerate(assignment))
