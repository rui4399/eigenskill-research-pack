def approved(digest,required,receipts):
    return sum(d==digest and s=="approved" for who,d,s in receipts)>=required
