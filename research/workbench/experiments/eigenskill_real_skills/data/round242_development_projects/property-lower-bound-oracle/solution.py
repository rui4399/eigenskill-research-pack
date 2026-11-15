def valid_index(values,target,index):
    return 0<=index<=len(values) and (index==len(values) or values[index]>=target)
