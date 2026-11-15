def approved(revision,quorum,records):
    return sum(r==revision and s=="pass" for r,w,s in records)>=quorum
