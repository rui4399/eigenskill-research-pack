def transfer(balances,source,target,amount):
    if source not in balances or target not in balances or amount<=0:
        return False
    balances[source]-=amount
    if balances[source]<0:
        return False
    balances[target]+=amount
    return True
