def verdict(target,records):
    return next((s for t,s in records if t==target),"unsupported")
