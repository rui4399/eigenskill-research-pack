def resolve(arguments,key,default,nullable):
    value=arguments.get(key) or default
    return (True,value)
