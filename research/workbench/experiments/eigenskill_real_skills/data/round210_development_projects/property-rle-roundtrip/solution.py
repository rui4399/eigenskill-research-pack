def runs(values):
    return [(x,values.count(x)) for x in dict.fromkeys(values)]
