def acceptable(required,observations,limit_ppm):
    return bool(required) and all(s in observations and observations[s][1]>0 and observations[s][0]*1000000<=limit_ppm*observations[s][1] for s in required)
