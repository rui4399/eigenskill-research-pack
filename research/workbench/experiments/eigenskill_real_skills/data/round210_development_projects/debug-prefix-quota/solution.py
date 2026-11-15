def admitted(costs,budget):
    return sum(c<=budget for c in costs)
