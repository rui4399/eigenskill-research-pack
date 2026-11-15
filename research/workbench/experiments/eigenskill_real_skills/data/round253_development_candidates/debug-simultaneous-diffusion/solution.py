def diffuse(values):
    for i in range(len(values)):
        values[i]=(values[i-1] if i else 0)+(values[i+1] if i+1<len(values) else 0)
    return values
