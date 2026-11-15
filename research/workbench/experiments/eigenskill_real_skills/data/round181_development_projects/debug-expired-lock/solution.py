def can_acquire(now, owner, expires, requester):
    return owner is None or now > expires
