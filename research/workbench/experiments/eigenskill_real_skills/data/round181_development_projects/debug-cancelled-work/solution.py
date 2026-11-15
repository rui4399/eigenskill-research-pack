def active_jobs(events):
    return sorted({j for j,s in events if s in ("queued","running")})
