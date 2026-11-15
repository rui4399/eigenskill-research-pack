def approved(signatures,trusted,revoked,threshold):
    return sum(s in trusted for s in signatures)>=threshold
