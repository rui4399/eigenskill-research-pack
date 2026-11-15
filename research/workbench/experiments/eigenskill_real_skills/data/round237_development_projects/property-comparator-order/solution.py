def valid_order(values,compare):
    return all(compare(x,x)==0 for x in values)
