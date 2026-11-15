def approved(author,revision,votes):
    return sum(d=="approve" and r==revision for u,r,d in votes)>=2
