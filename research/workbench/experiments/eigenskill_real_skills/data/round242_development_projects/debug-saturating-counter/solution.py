def counter(start,deltas,limit):
    return min(limit,max(0,start+sum(deltas)))
