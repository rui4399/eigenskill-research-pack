def covered(start,end,intervals):
    return sum(b-a for a,b in intervals)>=end-start
