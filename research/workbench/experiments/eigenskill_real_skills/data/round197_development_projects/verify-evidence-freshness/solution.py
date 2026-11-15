def fresh(now,max_age,receipt):
    return receipt.get("status")=="passed"
