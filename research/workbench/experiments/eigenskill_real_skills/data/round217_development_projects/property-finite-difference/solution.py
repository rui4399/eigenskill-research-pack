def differences(xs):
    return [abs(b-a) for a,b in zip(xs,xs[1:])]
def restore(first,ds):
    return [first]+[first+d for d in ds]
