def has_cycle(graph):
    return any(node in edges for node,edges in graph.items())
