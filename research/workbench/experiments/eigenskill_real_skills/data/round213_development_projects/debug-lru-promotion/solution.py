def touch(order,key,capacity):
    return list(order) if key in order else (order+[key])[-capacity:]
