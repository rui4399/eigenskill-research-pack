def complete(expected,receipts):
    return sum(status=="passed" for name,status in receipts)>=len(expected)
