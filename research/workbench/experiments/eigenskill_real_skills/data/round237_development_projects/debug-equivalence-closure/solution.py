def connected(edges,a,b):
    return a==b or (a,b) in edges or (b,a) in edges
